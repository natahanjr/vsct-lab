#!/usr/bin/env python3
"""Replay harness for the live VSCT path (F2).

Modes
-----
``--validate-day DAY``
    Replay ``analysis/out/dataset-DAY.ndjson.gz`` in **timestamp order**
    (the dataset file itself is archive-merge order, not time order), run the
    streaming feature builder, and compare every emitted feature vector with
    the frozen offline ``analysis/out/features-DAY.ndjson.gz`` by ``doc_id``.
    Exit 0 only if every vector is identical.  This is the correctness gate
    for using the live path at all.

``--score-day DAY --artifacts DIR``
    Same replay, but score each emitted event with the exported frozen
    artifacts and write enriched records (``--out``).  Used for the demo and
    the benchmark; ``--rate`` controls events/second for the benchmark.

The dataset is session-ordered; replay sorts by ``ts_epoch_ms`` (stable) so
that the streaming builder sees the same per-entity order the offline
two-pass builder used.  In production the indexer poll is likewise ordered by
``@timestamp``.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))
sys.path.insert(0, HERE)

import features as F  # noqa: E402
from live_features import LiveFeatureBuilder  # noqa: E402


def load_day(day: str) -> list[dict]:
    path = os.path.join(ROOT, "analysis", "out", f"dataset-{day}.ndjson.gz")
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))
    rows.sort(key=lambda r: (r.get("ts_epoch_ms") is None,
                             r.get("ts_epoch_ms") or 0))
    return rows


def validate(day: str, limit: int = 0) -> int:
    vocab = F.load_vocab()
    rows = load_day(day)
    if limit:
        rows = rows[:limit]
    print(f"replay: {len(rows)} records from {day} (time-sorted)")

    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE f (doc_id TEXT PRIMARY KEY, feats TEXT)")
    builder = LiveFeatureBuilder(vocab)

    def emit(evs):
        db.executemany(
            "INSERT OR REPLACE INTO f VALUES (?,?)",
            [(ev["rec"]["doc_id"], json.dumps(ev["features"], sort_keys=True))
             for ev in evs])

    t0 = time.time()
    for i, rec in enumerate(rows, 1):
        emit(builder.ingest(rec))
        if i % 50000 == 0:
            print(f"  ingested {i} ...")
    emit(builder.flush())
    dt = time.time() - t0
    print(f"streamed {builder.n_in} -> {builder.n_out} events in {dt:.1f}s "
          f"({builder.n_in/dt:,.0f} ev/s single core)")

    path = os.path.join(ROOT, "analysis", "out", f"features-{day}.ndjson.gz")
    n_off = n_cmp = n_bad = n_missing = 0
    shown = 0
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            n_off += 1
            row = db.execute("SELECT feats FROM f WHERE doc_id=?",
                             (r.get("doc_id"),)).fetchone()
            if row is None:
                n_missing += 1
                continue
            n_cmp += 1
            got = json.loads(row[0])
            want = r.get("features") or {}
            if got != want:
                n_bad += 1
                if shown < 5:
                    shown += 1
                    keys = set(got) | set(want)
                    diff = {k: (want.get(k), got.get(k)) for k in keys
                            if want.get(k) != got.get(k)}
                    print(f"  MISMATCH {r.get('doc_id')}: {diff}")
    print(f"offline events {n_off} | compared {n_cmp} | "
          f"missing {n_missing} | mismatched {n_bad}")
    return 0 if n_bad == 0 and n_missing == 0 else 1


def score_day(day: str, artifacts: str, out: str, rate: float,
              limit: int = 0, offline_stratum: bool = False) -> int:
    from scorer import Scorer  # local import: only needed for scoring
    from stratum import StratumTracker

    sc = Scorer(artifacts)
    tracker = StratumTracker()
    rows = load_day(day)
    if limit:
        rows = rows[:limit]
    builder = LiveFeatureBuilder(F.load_vocab())
    out_path = out or os.path.join(HERE, "out", f"enriched-{day}.ndjson")

    n = 0
    lat = []
    t_start = time.time()
    with open(out_path, "w") as fo:
        def emit(evs):
            nonlocal n
            if not evs:
                return
            t = time.perf_counter()
            scored = sc.score_events([ev["features"] for ev in evs],
                                     [ev["rec"].get("vsct_stratum") for ev in evs])
            lat.append((time.perf_counter() - t) * 1000.0 / len(evs))
            for ev, s in zip(evs, scored):
                rec = {k: v for k, v in ev["rec"].items()
                       if k not in ("features", "vsct_stratum", "vsct_eps")}
                rec["vsct"] = {
                    "score": s["score"],
                    "alert": s["alert"],
                    "stratum": s["stratum"],
                    "stratum_threshold": s["stratum_threshold"],
                    "eps": ev["rec"].get("vsct_eps"),
                    "threshold": s["threshold"],
                    "model": sc.meta["tag"],
                }
                fo.write(json.dumps(rec, sort_keys=True) + "\n")
                n += 1
            if rate > 0:
                target = n / rate
                spent = time.time() - t_start
                if spent < target:
                    time.sleep(target - spent)

        for rec in rows:
            ts = rec.get("ts_epoch_ms")
            if offline_stratum or ts is None:
                rec["vsct_stratum"] = rec.get("stratum")
                rec["vsct_eps"] = None
            else:
                st, eps = tracker.update(rec["agent"], ts)
                rec["vsct_stratum"] = st
                rec["vsct_eps"] = round(eps, 3)
            emit(builder.ingest(rec))
        emit(builder.flush())

    lat.sort()
    p95 = lat[int(0.95 * (len(lat) - 1))] if lat else 0.0
    dt = time.time() - t_start
    print(f"scored {n} events in {dt:.1f}s -> {n/dt:,.0f} ev/s | "
          f"scoring p95 {p95:.2f} ms/bucket-event | out {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--validate-day")
    ap.add_argument("--score-day")
    ap.add_argument("--artifacts")
    ap.add_argument("--out")
    ap.add_argument("--rate", type=float, default=0.0,
                    help="target events/second for --score-day")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offline-stratum", action="store_true",
                    help="use the dataset's stratum field instead of the live "
                         "trailing-rate tracker (validation only)")
    args = ap.parse_args()
    if args.validate_day:
        return validate(args.validate_day, args.limit)
    if args.score_day:
        if not args.artifacts:
            sys.exit("--score-day requires --artifacts")
        return score_day(args.score_day, args.artifacts, args.out,
                         args.rate, args.limit, args.offline_stratum)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
