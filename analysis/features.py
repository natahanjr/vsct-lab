#!/usr/bin/env python3
"""VSCT analysis — Step 3: feature extraction (static + temporal/behavioral).

Implements pre-registration §5 on the labeled stream from Step 2:

  * **Static snapshot features** (per event, replication-compatible):
    rule level / rule id / rule groups (multi-hot), decoder and log source
    (one-hot), agent (one-hot), user/entity identifier (one-hot), Windows
    eventID and Linux audit type (one-hot), action indicators (exec, sudo,
    auth, failure, privilege, web, syscheck, root actor), log length.
  * **Temporal/behavioral features** (per entity `(agent, user)` 60 s window,
    inherited by each event of the window): event counts overall and by
    decoder-source family and by rule-group family; EWMA deviation z-score of
    the window count against the entity's own history; gap z-score of the
    event against the entity's inter-event gap history (log-gaps, EWMA);
    short behavioral sequence features with bounded lag (≤ 15 s within the
    window): counts of sudo-like (S), exec-like (E) and sensitive-access-like
    (F) events plus the ordered patterns S→E, E→F, S→F, S→E→F; and a coarse
    4-level UTC day-part (night / morning / afternoon / evening).

Design rules (frozen in this code):

  * **No feature may identify a collection session.** A feature that resolves
    the session (rather than the behaviour) lets a tree ensemble memorise the
    training sessions and transfers nothing to unseen sessions. step3-v1's
    continuous hour-of-day violated this and was removed in step3-v2 (see the
    DAYPARTS note above). Every candidate feature group is screened by
    `analysis/feature_admission.py` (session-grouped, held-out admission
    test) before it is admitted to the active feature set.

  * Entity key = ``<agent>|<user>``; user resolution priority: Windows
    subject/target user → `srcuser` → pam "for user X(uid=N)" → sshd
    "Accepted … for X" → `dstuser` → audit `acct` → `auid` → `uid`
    (numeric uid → name via the lab's evidence table {0: root, 1000: ubuntu,
    1001: labuser, 1002: svc-backup}; unknown numerics keep `uid:<n>`;
    unset auid 4294967295 → `unset`) → `unknown`.
  * Rule-group family = first group whose stripped name maps via
    GROUP_TO_FAMILY / prefix rules (syscheck*, authentication*, windows*);
    transport tags (syslog, " WEF") map to `other`.
  * Feature values are **sparse**: an absent key means 0.0.
  * Categorical vocabularies are built from **training-period events only**
    (`--build-vocab`), capped, and everything unseen maps to `other`.
  * Lab instrumentation keys (`vsct_*` audit keys) are **excluded** from all
    markers — they are verification instrumentation, not attacker-natural
    observables.
  * Temporal state (EWMA, gaps, bucket history) warms up over the full
    observed stream in day order (defender perspective; deterministic).
  * Memory-safe by construction: no per-event records are retained between
    passes; only compact per-event arrays (byte/float) and aggregates.

Stdlib only; deterministic output (gzip mtime=0, sorted keys).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")

FEATURES_VERSION = "step3-v2"
VOCAB_FILE = os.path.join(OUT, "features.vocab.json")

# Coarse time-of-day context. step3-v1 carried `temp.hour_sin` / `temp.hour_cos`
# — a *continuous* hour-of-day value with millisecond resolution. Because every
# collection session occupies a narrow, non-overlapping time window, that
# feature is a near-perfect *session identifier*: a tree ensemble can split the
# continuous arc at arbitrary precision and separate the training sessions
# perfectly, while carrying no information to unseen sessions. Measured on the
# week-1 dev corpus (session-grouped check, see analysis/feature_admission.py):
#   static.* + temp.hour_*  -> train FNR 0.0000, held-out FNR 0.8836 (gap +0.88)
#   static.* only            -> train FNR 0.7943, held-out FNR 0.8827 (gap +0.09)
#   static.* + everything else (no hour) -> train FNR 0.7460, held-out 0.8384
# i.e. the continuous hour feature bought perfect training fit and **zero**
# transfer, and it masked the genuine held-out benefit of the behavioural
# features. step3-v2 replaces it with a 4-level day-part categorical, which
# keeps the legitimate contextual signal (night vs business hours) but cannot
# resolve a single session. No outcome data from the test week was used.
DAYPARTS = ["night", "morning", "afternoon", "evening"]

BUCKET_MS = 60_000          # entity window: 60 s
SEQ_LAG_MS = 15_000         # bounded lag for ordered sequence patterns
EWMA_ALPHA = 0.3            # EWMA smoothing for z-scores (documented choice)

AGENTS = ["ubuntu-ep-1", "ubuntu-ep-2", "win-ep-1"]

SOURCE_FAMILIES = ["audit", "pam", "sudo", "sshd", "systemd", "web",
                   "syscheck", "syscollector", "ossec", "windows", "other"]
GROUP_FAMILIES = ["audit", "pam", "sudo", "sshd", "authentication",
                  "windows", "syscheck", "ossec", "sca", "other"]

UID_NAMES = {"0": "root", "1000": "ubuntu", "1001": "labuser",
             "1002": "svc-backup"}
UNSET_AUID = "4294967295"

CAPS = {  # vocabulary caps (top-N by frequency, tie-broken by name)
    "decoder": 16, "location": 12, "user": 24, "rule_id": 24,
    "rule_group": 24, "win_eventid": 16, "audit_type": 20,
}

DECODER_FAMILY = {
    "auditd": "audit", "solaris_bsm": "audit", "pam": "pam", "sudo": "sudo",
    "sshd": "sshd", "systemd": "systemd", "web-accesslog": "web",
    "syscollector": "syscollector", "ossec": "ossec",
    "windows_eventchannel": "windows",
}

GROUP_TO_FAMILY = {
    "audit": "audit", "pam": "pam", "sudo": "sudo", "sshd": "sshd",
    "ossec": "ossec", "sca": "sca",
}

# behavioral token patterns on full_log (case-insensitive)
TOKEN_S = re.compile(r"\bsudo\b|\bpolkit\b|pkexec|fodhelper|ms-settings|schtasks", re.I)
TOKEN_E = re.compile(r"EXECVE|syscall=59|PROCTITLE|newProcessName", re.I)
TOKEN_F = re.compile(
    r"/srv/|finance|payroll|shadow|authorized_keys|sudoers|backup-helper|svc-backup",
    re.I,
)

RE_FOR_USER = re.compile(r"for user ([A-Za-z0-9_.@-]+)\(uid=\d+\)")
RE_ACCEPTED = re.compile(r"Accepted \w+ for ([A-Za-z0-9_.@-]+)")
RE_ACCT = re.compile(r'acct="?([A-Za-z0-9_.@-]+)"?')
RE_AUID = re.compile(r"auid=(\d+)")
RE_UID = re.compile(r"\buid=(\d+)")
RE_AUDIT_TYPE = re.compile(r"audit(?:\[\d+\])?: (\w+)")
RE_FAILED = re.compile(r"res=failed|Failed password|authentication failure", re.I)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def map_uid(v) -> str:
    s = str(v)
    if s == UNSET_AUID:
        return "unset"
    return UID_NAMES.get(s, f"uid:{s}")


def daypart_of(ts_ms: int) -> str:
    """Coarse UTC time-of-day bucket (4 levels).

    Deliberately coarse: a continuous hour-of-day value resolves a single
    collection session (see the DAYPARTS note at the top of this file), which
    turns the feature into a session identifier. Integer hour + 6 h buckets
    cannot.
    """
    h = (int(ts_ms) // 3_600_000) % 24
    if h < 6:
        return "night"
    if h < 12:
        return "morning"
    if h < 18:
        return "afternoon"
    return "evening"


# ------------------------------------------------------------ extraction

def resolve_user(rec: dict) -> str:
    data = rec.get("data") or {}
    if isinstance(data, dict):
        win = (data.get("win") or {}).get("eventdata") or {}
        if isinstance(win, dict):
            for k in ("subjectUserName", "targetUserName"):
                v = win.get(k)
                if isinstance(v, str) and v:
                    return v
        v = data.get("srcuser")
        if isinstance(v, str) and v:
            return v
        fl = rec.get("full_log") or ""
        m = RE_FOR_USER.search(fl) or RE_ACCEPTED.search(fl)
        if m:
            return m.group(1)
        v = data.get("dstuser")
        if isinstance(v, str) and v:
            return v
        audit = data.get("audit")
        if isinstance(audit, dict):
            v = audit.get("acct")
            if v:
                return str(v)
            for k in ("auid", "uid", "euid"):
                v = audit.get(k)
                if v:
                    return map_uid(v)
    fl = rec.get("full_log") or ""
    m = RE_ACCT.search(fl)
    if m:
        return m.group(1)
    m = RE_AUID.search(fl)
    if m and m.group(1) != UNSET_AUID:
        return map_uid(m.group(1))
    m = RE_UID.search(fl)
    if m:
        return map_uid(m.group(1))
    return "unknown"


def source_family(decoder) -> str:
    if decoder is None:
        return "other"
    if str(decoder).startswith("syscheck"):
        return "syscheck"
    return DECODER_FAMILY.get(decoder, "other")


def group_family(groups: list[str]) -> str:
    for g in groups:
        gs = g.strip()
        fam = GROUP_TO_FAMILY.get(gs)
        if fam:
            return fam
        if gs.startswith("syscheck"):
            return "syscheck"
        if gs.startswith("authentication"):
            return "authentication"
        if gs.startswith("windows"):
            return "windows"
    return "other"


def audit_type(rec: dict):
    data = rec.get("data") or {}
    if isinstance(data, dict):
        a = data.get("audit")
        if isinstance(a, dict) and a.get("type"):
            return str(a["type"])
    fl = rec.get("full_log") or ""
    m = RE_AUDIT_TYPE.search(fl)
    return m.group(1) if m else None


def win_eventid(rec: dict):
    data = rec.get("data") or {}
    if isinstance(data, dict):
        w = data.get("win") or {}
        s = w.get("system") or {}
        eid = s.get("eventID")
        if eid is not None:
            return str(eid)
    return None


def rule_groups(rec: dict) -> list[str]:
    g = rec.get("rule_groups")
    return [str(x) for x in g] if isinstance(g, list) else []


def tokens(full_log: str) -> tuple[bool, bool, bool]:
    fl = full_log or ""
    return (bool(TOKEN_S.search(fl)), bool(TOKEN_E.search(fl)),
            bool(TOKEN_F.search(fl)))


def action_flags(rec: dict, tok: tuple[bool, bool, bool]) -> dict[str, float]:
    data = rec.get("data") or {}
    decoder = rec.get("decoder")
    atype = audit_type(rec) or ""
    fl = rec.get("full_log") or ""
    flags = {}
    flags["is_execve"] = 1.0 if (tok[1] or atype == "EXECVE") else 0.0
    flags["is_sudo_cmd"] = 1.0 if decoder == "sudo" else 0.0
    flags["is_auth"] = 1.0 if decoder in ("pam", "sshd") or atype in (
        "USER_ACCT", "USER_START", "USER_LOGIN", "CRED_ACQ", "CRED_DISP"
    ) else 0.0
    flags["is_failed_auth"] = 1.0 if RE_FAILED.search(fl) else 0.0
    priv = 0.0
    root_actor = 0.0
    if isinstance(data, dict):
        a = data.get("audit")
        if isinstance(a, dict):
            uid, euid = str(a.get("uid", "")), str(a.get("euid", ""))
            if euid == "0" and uid not in ("0", ""):
                priv = 1.0
            if uid == "0":
                root_actor = 1.0
        win = (data.get("win") or {}).get("eventdata") or {}
        if isinstance(win, dict):
            ml = str(win.get("mandatoryLabel", ""))
            if "S-1-16-12288" in ml or "S-1-16-16384" in ml:
                priv = 1.0
    flags["is_root_actor"] = root_actor
    flags["is_privileged"] = priv
    flags["is_web"] = 1.0 if decoder == "web-accesslog" else 0.0
    flags["is_syscheck"] = 1.0 if str(decoder).startswith("syscheck") else 0.0
    return flags


def extract_record(rec: dict):
    """Per-event extraction shared by both passes (no retention)."""
    ts = rec.get("ts_epoch_ms")
    user = resolve_user(rec)
    tok = tokens(rec.get("full_log") or "")
    return ts, user, tok, audit_type(rec), rule_groups(rec)


# ------------------------------------------------------------------ vocab

def build_vocab(days: list[str]) -> dict:
    counts: dict[str, Counter] = {
        "decoder": Counter(), "location": Counter(), "user": Counter(),
        "rule_id": Counter(), "rule_group": Counter(),
        "win_eventid": Counter(), "audit_type": Counter(),
    }
    n_used = 0
    for day in days:
        path = os.path.join(OUT, f"dataset-{day}.ndjson.gz")
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["status"] not in ("benign", "malicious"):
                    continue
                n_used += 1
                if r.get("decoder") is not None:
                    counts["decoder"][r["decoder"]] += 1
                if r.get("location") is not None:
                    counts["location"][r["location"]] += 1
                counts["user"][resolve_user(r)] += 1
                if r.get("rule_id") is not None:
                    counts["rule_id"][str(r["rule_id"])] += 1
                for g in rule_groups(r):
                    counts["rule_group"][g] += 1
                we = win_eventid(r)
                if we is not None:
                    counts["win_eventid"][we] += 1
                at = audit_type(r)
                if at is not None:
                    counts["audit_type"][at] += 1
    vocab = {"version": FEATURES_VERSION, "generated_from_days": days,
             "events_used": n_used, "caps": CAPS, "categories": {}}
    for key, cap in CAPS.items():
        top = sorted(counts[key].items(), key=lambda kv: (-kv[1], kv[0]))[:cap]
        vocab["categories"][key] = [k for k, _ in top]
    return vocab


def load_vocab() -> dict:
    with open(VOCAB_FILE) as f:
        return json.load(f)


def vocab_set(vocab: dict, key: str) -> set[str]:
    return set(vocab["categories"].get(key, []))


def feature_keys(vocab: dict) -> list[str]:
    keys = [
        "static.rule_level", "static.has_rule", "static.log_len",
        "static.flag.is_execve", "static.flag.is_sudo_cmd",
        "static.flag.is_auth", "static.flag.is_failed_auth",
        "static.flag.is_privileged", "static.flag.is_web",
        "static.flag.is_syscheck", "static.flag.is_root_actor",
        "temp.count_60", "temp.z_count", "temp.z_gap",
        "temp.seq.n_S", "temp.seq.n_E", "temp.seq.n_F",
        "temp.seq.SE", "temp.seq.EF", "temp.seq.SF", "temp.seq.SEF",
    ]
    for dp in DAYPARTS:
        keys.append(f"temp.daypart={dp}")
    for fam in SOURCE_FAMILIES:
        keys.append(f"temp.src.{fam}")
    for fam in GROUP_FAMILIES:
        keys.append(f"temp.grp.{fam}")
    for a in AGENTS:
        keys.append(f"static.agent={a}")
    keys.append("static.agent=other")
    for cat in ("decoder", "location", "user", "rule_id", "rule_group",
                "win_eventid", "audit_type"):
        for v in vocab["categories"].get(cat, []):
            keys.append(f"static.{cat}={v}")
        keys.append(f"static.{cat}=other")
    return keys


# ------------------------------------------------------------------ state

class TemporalState:
    """Per-entity streaming state carried across days (deterministic)."""

    def __init__(self):
        self.bucket_count_mean: dict[str, float] = {}
        self.bucket_count_var: dict[str, float] = {}
        self.gap_mean: dict[str, float] = {}
        self.gap_var: dict[str, float] = {}
        self.last_ts: dict[str, int] = {}


TB = [(bool(b & 1), bool(b & 2), bool(b & 4)) for b in range(8)]


# ------------------------------------------------------------------- build

def build_day(day: str, vocab: dict, state: TemporalState) -> dict:
    in_path = os.path.join(OUT, f"dataset-{day}.ndjson.gz")
    out_path = os.path.join(OUT, f"features-{day}.ndjson.gz")

    voc = {k: vocab_set(vocab, k) for k in CAPS}

    # ---------------- pass 1: compact per-seq arrays + bucket/entity aggregates
    tok_bytes = bytearray()
    entity_ts: dict[str, list[tuple[int, int]]] = defaultdict(list)
    buckets: dict[tuple[str, int], dict] = {}
    token_events: dict[tuple[str, int], list[tuple[int, int]]] = defaultdict(list)
    n = 0
    with gzip.open(in_path, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            ts, user, tok, _at, groups = extract_record(r)
            mask = (1 if tok[0] else 0) | (2 if tok[1] else 0) | (4 if tok[2] else 0)
            tok_bytes.append(mask)
            if ts is not None:
                entity = f"{r['agent']}|{user}"
                bid = ts // BUCKET_MS
                bkey = (entity, bid)
                b = buckets.get(bkey)
                if b is None:
                    b = buckets[bkey] = {
                        "count": 0, "src": Counter(), "grp": Counter(),
                        "n_S": 0, "n_E": 0, "n_F": 0,
                    }
                b["count"] += 1
                b["src"][source_family(r.get("decoder"))] += 1
                b["grp"][group_family(groups)] += 1
                if mask:
                    b["n_S"] += int(tok[0]); b["n_E"] += int(tok[1]); b["n_F"] += int(tok[2])
                    token_events[bkey].append((ts, n))
                entity_ts[entity].append((ts, n))
            n += 1

    # ordered sequence patterns per bucket (bounded lag, in-bucket order)
    seqp: dict[tuple[str, int], dict] = {}
    pattern_bucket_counts = Counter()
    for bkey, evs in token_events.items():
        evs.sort()
        p = {"SE": 0, "EF": 0, "SF": 0, "SEF": 0}
        for i in range(len(evs)):
            t_i, s_i = evs[i]
            ti = TB[tok_bytes[s_i]]
            for j in range(i + 1, len(evs)):
                t_j, s_j = evs[j]
                if t_j - t_i > SEQ_LAG_MS:
                    break
                tj = TB[tok_bytes[s_j]]
                if ti[0] and tj[1]:
                    p["SE"] = 1
                if ti[1] and tj[2]:
                    p["EF"] = 1
                if ti[0] and tj[2]:
                    p["SF"] = 1
        for i in range(len(evs)):
            t_i, s_i = evs[i]
            if not TB[tok_bytes[s_i]][0]:
                continue
            for j in range(i + 1, len(evs)):
                t_j, s_j = evs[j]
                if t_j - t_i > SEQ_LAG_MS:
                    break
                if not TB[tok_bytes[s_j]][1]:
                    continue
                for k2 in range(j + 1, len(evs)):
                    t_k, s_k = evs[k2]
                    if t_k - t_j > SEQ_LAG_MS:
                        break
                    if TB[tok_bytes[s_k]][2]:
                        p["SEF"] = 1
        seqp[bkey] = p
        for pk, pv in p.items():
            if pv:
                pattern_bucket_counts[pk] += 1

    # bucket-count z-scores (EWMA over the entity's bucket history, in order)
    z_count: dict[tuple[str, int], float] = {}
    for (entity, bid), b in sorted(buckets.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        mean = state.bucket_count_mean.get(entity)
        var = state.bucket_count_var.get(entity)
        if mean is None:
            z_count[(entity, bid)] = 0.0
            state.bucket_count_mean[entity] = float(b["count"])
            state.bucket_count_var[entity] = 1.0
        else:
            z = (b["count"] - mean) / math.sqrt(max(var, 1e-9) + 1.0)
            z_count[(entity, bid)] = max(-30.0, min(30.0, z))
            state.bucket_count_mean[entity] = EWMA_ALPHA * b["count"] + (1 - EWMA_ALPHA) * mean
            state.bucket_count_var[entity] = (
                EWMA_ALPHA * (b["count"] - mean) ** 2
                + (1 - EWMA_ALPHA) * var
            )

    # per-event gap z-scores (log-gaps, EWMA per entity, across days)
    z_gap = [0.0] * n
    for entity, evs in entity_ts.items():
        evs.sort()
        prev = state.last_ts.get(entity)
        for ts, seq in evs:
            if prev is not None:
                gap = max(ts - prev, 0)
                lg = math.log1p(gap)
                gm = state.gap_mean.get(entity)
                gv = state.gap_var.get(entity)
                if gm is None:
                    state.gap_mean[entity] = lg
                    state.gap_var[entity] = 1.0
                else:
                    z_gap[seq] = max(-30.0, min(30.0, (lg - gm) / math.sqrt(max(gv, 1e-9) + 1.0)))
                    state.gap_mean[entity] = EWMA_ALPHA * lg + (1 - EWMA_ALPHA) * gm
                    state.gap_var[entity] = EWMA_ALPHA * (lg - gm) ** 2 + (1 - EWMA_ALPHA) * gv
            prev = ts
        if prev is not None:
            state.last_ts[entity] = prev

    # ---------------- pass 2: assemble sparse feature dicts + write
    tmp = out_path + ".tmp"
    tok_counter = Counter()
    pattern_counts = Counter()
    with gzip.open(in_path, "rt", encoding="utf-8") as f, open(tmp, "wb") as raw_out:
        with gzip.GzipFile(fileobj=raw_out, mode="wb", compresslevel=6, mtime=0) as gz:
            i = -1
            for line in f:
                i += 1
                r = json.loads(line)
                ts, user, tok, at, groups = extract_record(r)
                entity = f"{r['agent']}|{user}"
                feats: dict[str, float] = {}

                # static numerics / flags
                rule_id = str(r["rule_id"]) if r.get("rule_id") is not None else None
                feats["static.rule_level"] = float(r.get("rule_level") or 0)
                feats["static.has_rule"] = 1.0 if rule_id is not None else 0.0
                feats["static.log_len"] = float(len(r.get("full_log") or ""))
                for k, v in action_flags(r, tok).items():
                    feats[f"static.flag.{k}"] = v

                # static one-hots (sparse: only active keys; unseen -> other)
                dec = r.get("decoder")
                if dec is not None:
                    key = dec if dec in voc["decoder"] else "other"
                    feats[f"static.decoder={key}"] = 1.0
                loc = r.get("location")
                if loc is not None:
                    key = loc if loc in voc["location"] else "other"
                    feats[f"static.location={key}"] = 1.0
                key = user if user in voc["user"] else "other"
                feats[f"static.user={key}"] = 1.0
                if rule_id is not None:
                    key = rule_id if rule_id in voc["rule_id"] else "other"
                    feats[f"static.rule_id={key}"] = 1.0
                seen = set()
                for g in groups:
                    seen.add(g if g in voc["rule_group"] else "other")
                for key in seen:
                    feats[f"static.rule_group={key}"] = 1.0
                we = win_eventid(r)
                if we is not None:
                    key = we if we in voc["win_eventid"] else "other"
                    feats[f"static.win_eventid={key}"] = 1.0
                if at is not None:
                    key = at if at in voc["audit_type"] else "other"
                    feats[f"static.audit_type={key}"] = 1.0
                agent = r["agent"]
                feats[f"static.agent={agent if agent in AGENTS else 'other'}"] = 1.0

                if ts is not None:
                    bkey = (entity, ts // BUCKET_MS)
                    b = buckets[bkey]
                    feats["temp.count_60"] = float(b["count"])
                    feats["temp.z_count"] = z_count[bkey]
                    feats["temp.z_gap"] = z_gap[i]
                    for fam, c in b["src"].items():
                        feats[f"temp.src.{fam}"] = float(c)
                    for fam, c in b["grp"].items():
                        feats[f"temp.grp.{fam}"] = float(c)
                    feats["temp.seq.n_S"] = float(min(b["n_S"], 20))
                    feats["temp.seq.n_E"] = float(min(b["n_E"], 20))
                    feats["temp.seq.n_F"] = float(min(b["n_F"], 20))
                    p = seqp.get(bkey)
                    if p:
                        for pk in ("SE", "EF", "SF", "SEF"):
                            if p.get(pk):
                                feats[f"temp.seq.{pk}"] = 1.0
                                pattern_counts[pk] += 1
                    dp = daypart_of(ts)
                    feats[f"temp.daypart={dp}"] = 1.0

                if tok[0]:
                    tok_counter["S"] += 1
                if tok[1]:
                    tok_counter["E"] += 1
                if tok[2]:
                    tok_counter["F"] += 1

                out = {k: r[k] for k in r if k not in ("data", "full_log")}
                out["features"] = feats
                gz.write(json.dumps(out, sort_keys=True,
                                    separators=(",", ":")).encode() + b"\n")
    os.replace(tmp, out_path)

    report = {
        "day": day,
        "features_version": FEATURES_VERSION,
        "events": n,
        "token_events": dict(tok_counter),
        "pattern_buckets": dict(pattern_bucket_counts),
        "pattern_events": dict(pattern_counts),
        "buckets": len(buckets),
        "entities": len(entity_ts),
        "vocab_file": os.path.relpath(VOCAB_FILE, ROOT),
        "vocab_sha256": sha256_file(VOCAB_FILE),
        "input_file": os.path.relpath(in_path, ROOT),
        "input_sha256": sha256_file(in_path),
        "output_file": os.path.relpath(out_path, ROOT),
        "output_sha256": sha256_file(out_path),
        "output_bytes": os.path.getsize(out_path),
    }
    return report


# -------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--day", help="build a single day only")
    ap.add_argument("--build-vocab", action="store_true",
                    help="(re)build features.vocab.json from dataset days")
    ap.add_argument("--vocab-days",
                    help="comma-separated dataset days for vocab building "
                         "(default: all available)")
    args = ap.parse_args()

    days = sorted(f[len("dataset-"):-len(".ndjson.gz")]
                  for f in os.listdir(OUT)
                  if f.startswith("dataset-") and f.endswith(".ndjson.gz"))
    if not days:
        print("no dataset days found; run analysis/dataset.py first", file=sys.stderr)
        return 1

    if args.build_vocab or not os.path.exists(VOCAB_FILE):
        vdays = args.vocab_days.split(",") if args.vocab_days else days
        vocab = build_vocab(vdays)
        with open(VOCAB_FILE, "w") as f:
            json.dump(vocab, f, indent=2, sort_keys=True)
            f.write("\n")
        print(f"vocab built from {vdays}: {vocab['events_used']} events, "
              f"sha {sha256_file(VOCAB_FILE)[:12]}")

    vocab = load_vocab()
    all_keys = feature_keys(vocab)
    print(f"feature space: {len(all_keys)} keys "
          f"(vocab {os.path.basename(VOCAB_FILE)} sha {sha256_file(VOCAB_FILE)[:12]})")

    if args.day:
        days = [d for d in days if d == args.day]
        if not days:
            print(f"no dataset day {args.day}", file=sys.stderr)
            return 1

    state = TemporalState()
    for day in days:
        report = build_day(day, vocab, state)
        with open(os.path.join(OUT, f"features-{day}.report.json"), "w") as f:
            json.dump(report, f, indent=2, sort_keys=True)
            f.write("\n")
        print(f"{day}: {report['events']} events -> {report['output_file']} "
              f"({report['output_bytes']/1e6:.1f} MB) | tokens {report['token_events']} "
              f"| pattern-buckets {report['pattern_buckets']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
