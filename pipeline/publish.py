#!/usr/bin/env python3
"""Publish recorded alerts into the Redis stream (demo / benchmark).

Reads a recorded dataset day, selects a time window (optionally around one
session), and XADDs each record to ``vsct:alerts`` at a controlled rate.  The
service consumes, scores and writes back — this is the replay half of the
live-path demo.

    python pipeline/publish.py --day 2026-10-18 \
        --session 20261018T040847-low-win1-t1548_002 --pre 600 --rate 50
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))

STREAM = "vsct:alerts"


def load_day(day: str) -> list[dict]:
    path = os.path.join(ROOT, "analysis", "out", f"dataset-{day}.ndjson.gz")
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))
    rows.sort(key=lambda r: (r.get("ts_epoch_ms") is None,
                             r.get("ts_epoch_ms") or 0))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--day", required=True)
    ap.add_argument("--session", help="center the window on this session_id")
    ap.add_argument("--pre", type=float, default=600.0,
                    help="seconds before the session to include (state warmup)")
    ap.add_argument("--post", type=float, default=60.0)
    ap.add_argument("--rate", type=float, default=0.0,
                    help="events/second (0 = as fast as possible)")
    ap.add_argument("--redis-url", default="redis://127.0.0.1:6379/0")
    ap.add_argument("--stream", default=STREAM)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    import redis
    r = redis.Redis.from_url(args.redis_url, decode_responses=True)
    rows = load_day(args.day)

    if args.session:
        ses = [x for x in rows if x.get("session_id") == args.session]
        if not ses:
            sys.exit(f"session {args.session} not in {args.day}")
        first = min(x["ts_epoch_ms"] for x in ses)
        last = max(x["ts_epoch_ms"] for x in ses)
        lo, hi = first - int(args.pre * 1000), last + int(args.post * 1000)
        rows = [x for x in rows if lo <= (x.get("ts_epoch_ms") or 0) <= hi]
        print(f"session {args.session}: {len(ses)} events | window "
              f"{(hi-lo)/60000:.1f} min | {len(rows)} records")
    if args.limit:
        rows = rows[:args.limit]

    t0 = time.time()
    n = 0
    for rec in rows:
        rec["published_ms"] = time.time() * 1000.0
        r.xadd(args.stream, {"rec": json.dumps(rec, sort_keys=True)},
               maxlen=200000, approximate=True)
        n += 1
        if args.rate > 0 and n % 50 == 0:
            target = n / args.rate
            spent = time.time() - t0
            if spent < target:
                time.sleep(target - spent)
        if n % 10000 == 0:
            print(f"  published {n} ...")
    dt = time.time() - t0
    print(f"published {n} records in {dt:.1f}s ({n/dt:,.0f} ev/s) "
          f"to {args.stream}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
