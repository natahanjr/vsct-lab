#!/usr/bin/env python3
"""Streaming feature builder for the live VSCT path (F2, Option C).

This is a faithful *streaming* re-implementation of the frozen feature
semantics in ``analysis/features.py`` (FEATURES_VERSION = step3-v2):

  * per-event static features (rule/decoder/agent/user/action flags/...),
  * per-entity ``(agent, user)`` 60 s buckets; every event of a bucket
    inherits the bucket's **final** aggregates, so a bucket is emitted only
    when it closes (bounded event-to-decision delay of one bucket),
  * EWMA z-scores of the bucket count and of the inter-event gap,
  * ordered S/E/F sequence patterns within the bucket (pairwise lag <= 15 s),
  * coarse UTC day-part.

Why the bucket delay: the offline pipeline assigns each event the totals of
its whole 60 s bucket, including later events.  A live path cannot know the
future, so it closes the bucket and then emits.  This is why the live path
reports two latencies separately (see pipeline/README.md): *scoring* latency
(feature vector -> score -> decision, the p95 < 100 ms claim) and
*event-to-enriched* latency (includes the bucket wait).

Correctness gate: ``pipeline/replay.py --validate-day`` replays a recorded
day through this builder and compares every feature vector with the frozen
offline ``features-<day>.ndjson.gz`` output.  It must match exactly.
"""
from __future__ import annotations

import math
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))

import features as F  # noqa: E402

TB = [(bool(b & 1), bool(b & 2), bool(b & 4)) for b in range(8)]


class _Bucket:
    __slots__ = ("count", "src", "grp", "nS", "nE", "nF", "tokens", "events")

    def __init__(self) -> None:
        self.count = 0
        self.src: Counter = Counter()
        self.grp: Counter = Counter()
        self.nS = self.nE = self.nF = 0
        self.tokens: list[tuple[int, int, int]] = []  # (ts, order, mask)
        self.events: list[dict] = []


class LiveFeatureBuilder:
    """Accepts dataset-shaped records in timestamp order; emits per-bucket.

    ``ingest(rec)`` returns the list of events whose buckets closed because
    of this record (possibly empty).  ``flush()`` closes everything left.
    Each emitted event is the original record dict plus ``features`` (the
    frozen sparse feature dict) and ``entity`` / ``z_gap`` bookkeeping.
    """

    def __init__(self, vocab: dict) -> None:
        self.vocab = vocab
        self.voc = {k: F.vocab_set(vocab, k) for k in F.CAPS}
        self.cols = F.feature_keys(vocab)
        self.state = F.TemporalState()
        self.buckets: dict[tuple[str, int], _Bucket] = {}
        self.n_in = 0
        self.n_out = 0

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _clamp(z: float) -> float:
        return max(-30.0, min(30.0, z))

    def _static(self, r: dict, user: str, tok: tuple, at, groups: list) -> dict:
        feats: dict[str, float] = {}
        rule_id = str(r["rule_id"]) if r.get("rule_id") is not None else None
        feats["static.rule_level"] = float(r.get("rule_level") or 0)
        feats["static.has_rule"] = 1.0 if rule_id is not None else 0.0
        feats["static.log_len"] = float(len(r.get("full_log") or ""))
        for k, v in F.action_flags(r, tok).items():
            feats[f"static.flag.{k}"] = v

        dec = r.get("decoder")
        if dec is not None:
            feats[f"static.decoder={dec if dec in self.voc['decoder'] else 'other'}"] = 1.0
        loc = r.get("location")
        if loc is not None:
            feats[f"static.location={loc if loc in self.voc['location'] else 'other'}"] = 1.0
        feats[f"static.user={user if user in self.voc['user'] else 'other'}"] = 1.0
        if rule_id is not None:
            feats[f"static.rule_id={rule_id if rule_id in self.voc['rule_id'] else 'other'}"] = 1.0
        seen = set()
        for g in groups:
            seen.add(g if g in self.voc["rule_group"] else "other")
        for key in seen:
            feats[f"static.rule_group={key}"] = 1.0
        we = F.win_eventid(r)
        if we is not None:
            feats[f"static.win_eventid={we if we in self.voc['win_eventid'] else 'other'}"] = 1.0
        if at is not None:
            feats[f"static.audit_type={at if at in self.voc['audit_type'] else 'other'}"] = 1.0
        agent = r["agent"]
        feats[f"static.agent={agent if agent in F.AGENTS else 'other'}"] = 1.0
        return feats

    def _gap_z(self, entity: str, ts: int) -> float:
        """Offline per-event log-gap EWMA z (analysis/features.py pass 1)."""
        prev = self.state.last_ts.get(entity)
        z = 0.0
        if prev is not None:
            gap = max(ts - prev, 0)
            lg = math.log1p(gap)
            gm = self.state.gap_mean.get(entity)
            gv = self.state.gap_var.get(entity)
            if gm is None:
                self.state.gap_mean[entity] = lg
                self.state.gap_var[entity] = 1.0
            else:
                z = self._clamp((lg - gm) / math.sqrt(max(gv, 1e-9) + 1.0))
                self.state.gap_mean[entity] = F.EWMA_ALPHA * lg + (1 - F.EWMA_ALPHA) * gm
                self.state.gap_var[entity] = (
                    F.EWMA_ALPHA * (lg - gm) ** 2 + (1 - F.EWMA_ALPHA) * gv
                )
        self.state.last_ts[entity] = ts
        return z

    def _close(self, key: tuple[str, int]) -> list[dict]:
        entity, _bid = key
        b = self.buckets.pop(key)

        mean = self.state.bucket_count_mean.get(entity)
        if mean is None:
            z_count = 0.0
            self.state.bucket_count_mean[entity] = float(b.count)
            self.state.bucket_count_var[entity] = 1.0
        else:
            var = self.state.bucket_count_var[entity]
            z_count = self._clamp(
                (b.count - mean) / math.sqrt(max(var, 1e-9) + 1.0))
            self.state.bucket_count_mean[entity] = (
                F.EWMA_ALPHA * b.count + (1 - F.EWMA_ALPHA) * mean)
            self.state.bucket_count_var[entity] = (
                F.EWMA_ALPHA * (b.count - mean) ** 2
                + (1 - F.EWMA_ALPHA) * var)

        seq = self._seq_patterns(b.tokens)
        out = []
        for ev in b.events:
            feats = dict(ev["static"])
            feats["temp.count_60"] = float(b.count)
            feats["temp.z_count"] = z_count
            feats["temp.z_gap"] = ev["z_gap"]
            for fam, c in b.src.items():
                feats[f"temp.src.{fam}"] = float(c)
            for fam, c in b.grp.items():
                feats[f"temp.grp.{fam}"] = float(c)
            feats["temp.seq.n_S"] = float(min(b.nS, 20))
            feats["temp.seq.n_E"] = float(min(b.nE, 20))
            feats["temp.seq.n_F"] = float(min(b.nF, 20))
            for pk in ("SE", "EF", "SF", "SEF"):
                if seq[pk]:
                    feats[f"temp.seq.{pk}"] = 1.0
            feats[f"temp.daypart={F.daypart_of(ev['ts'])}"] = 1.0
            ev["features"] = feats
            out.append(ev)
            self.n_out += 1
        return out

    @staticmethod
    def _seq_patterns(tokens: list[tuple[int, int, int]]) -> dict[str, int]:
        p = {"SE": 0, "EF": 0, "SF": 0, "SEF": 0}
        evs = sorted(tokens)  # (ts, order) — matches the offline (ts, seq) order
        for i in range(len(evs)):
            t_i, _o_i, s_i = evs[i]
            ti = TB[s_i]
            for j in range(i + 1, len(evs)):
                t_j, _o_j, s_j = evs[j]
                if t_j - t_i > F.SEQ_LAG_MS:
                    break
                tj = TB[s_j]
                if ti[0] and tj[1]:
                    p["SE"] = 1
                if ti[1] and tj[2]:
                    p["EF"] = 1
                if ti[0] and tj[2]:
                    p["SF"] = 1
                if not ti[0] or not tj[1]:
                    continue
                for k2 in range(j + 1, len(evs)):
                    t_k, _o_k, s_k = evs[k2]
                    if t_k - t_j > F.SEQ_LAG_MS:
                        break
                    if TB[s_k][2]:
                        p["SEF"] = 1
        return p

    def _advance(self, entity: str, bid: int) -> list[dict]:
        ready: list[dict] = []
        old = sorted((k for k in self.buckets
                      if k[0] == entity and k[1] < bid), key=lambda k: k[1])
        for k in old:
            ready.extend(self._close(k))
        return ready

    # ---------------------------------------------------------------- api
    def ingest(self, rec: dict) -> list[dict]:
        self.n_in += 1
        ts, user, tok, at, groups = F.extract_record(rec)
        entity = f"{rec['agent']}|{user}"
        ev = {
            "rec": rec,
            "entity": entity,
            "ts": ts,
            "tok": tok,
            "static": self._static(rec, user, tok, at, groups),
            "z_gap": 0.0,
        }
        if ts is None:
            ev["features"] = dict(ev["static"])
            self.n_out += 1
            return [ev]
        bid = ts // F.BUCKET_MS
        ready = self._advance(entity, bid)
        key = (entity, bid)
        b = self.buckets.get(key)
        if b is None:
            b = self.buckets[key] = _Bucket()
        ev["z_gap"] = self._gap_z(entity, ts)
        mask = (1 if tok[0] else 0) | (2 if tok[1] else 0) | (4 if tok[2] else 0)
        b.count += 1
        b.src[F.source_family(rec.get("decoder"))] += 1
        b.grp[F.group_family(groups)] += 1
        if mask:
            b.nS += int(tok[0])
            b.nE += int(tok[1])
            b.nF += int(tok[2])
            b.tokens.append((ts, self.n_in, mask))
        b.events.append(ev)
        return ready

    def flush(self) -> list[dict]:
        ready: list[dict] = []
        for k in sorted(self.buckets, key=lambda k: (k[0], k[1])):
            ready.extend(self._close(k))
        return ready
