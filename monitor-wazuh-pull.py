#!/usr/bin/env python3
"""Wazuh docker pull progress monitor.

Computes approximate overall download-% from the compose pull log
(sum of bytes seen per layer / sum of layer totals seen).

Usage:
  monitor-wazuh-pull.py --log FILE --once           # print current status
  monitor-wazuh-pull.py --log FILE --until 45       # exit when overall >= 45%
"""
import argparse
import os
import re
import time

LINE = re.compile(r'([0-9a-f]{12})\s+Downloading\s+\[\s*=*[>\s]*\]\s+([0-9.]+)\s*(k|M|G)B\s*/\s*([0-9.]+)\s*(k|M|G)B')
COMPLETE = re.compile(r'([0-9a-f]{12})\s+(?:Download complete|Pull complete)')

MULT = {'k': 1e3, 'M': 1e6, 'G': 1e9}


def parse(path):
    size, have, done = {}, {}, set()
    try:
        with open(path, 'r', errors='ignore') as f:
            for ln in f:
                m = LINE.search(ln)
                if m:
                    lid, x, xu, y, yu = m.groups()
                    cur = float(x) * MULT[xu]
                    tot = float(y) * MULT[yu]
                    size[lid] = max(size.get(lid, 0.0), tot)
                    have[lid] = min(cur, size[lid])
                    done.discard(lid)
                    continue
                c = COMPLETE.search(ln)
                if c and c.group(1) in size:
                    have[c.group(1)] = size[c.group(1)]
                    done.add(c.group(1))
    except FileNotFoundError:
        pass
    total = sum(size.values())
    got = sum(have.get(k, 0.0) for k in size)
    pct = 100.0 * got / total if total else 0.0
    return pct, got, total, done, size, have


def gb(b):
    return b / 1e9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--log', required=True)
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--until', type=float, default=None)
    ap.add_argument('--interval', type=float, default=20)
    ap.add_argument('--marker', default='WAZUH DEPLOY FINISHED')
    ap.add_argument('--stall-exit', type=float, default=1500, help='exit if no change for N seconds')
    args = ap.parse_args()

    last_change = time.time()
    last_state = None
    while True:
        pct, got, tot, done, size, have = parse(args.log)
        try:
            st = os.stat(args.log)
            state = (st.st_size, round(pct, 3))
        except OSError:
            state = (0, pct)
        if state != last_state:
            last_state = state
            last_change = time.time()

        try:
            with open(args.log, errors='ignore') as f:
                finished = args.marker in f.read()
        except FileNotFoundError:
            finished = False

        line = f"[{time.strftime('%H:%M:%S')}] download {pct:5.1f}%  ({gb(got):.2f} / {gb(tot):.2f} GB)"

        if args.once:
            print(line)
            inflight = sorted(
                ((v, k, have.get(k, 0.0)) for k, v in size.items()
                 if k not in done and have.get(k, 0.0) < v),
                reverse=True,
            )[:4]
            for v, k, h in inflight:
                print(f"    {k}  {h/1e6:6.1f} / {v/1e6:6.1f} MB")
            print(f"    layers complete: {len(done)}/{len(size)}")
            if finished:
                print("    deploy marker already present (pull/start finished)")
            return

        print(line, flush=True)
        if finished:
            print("DEPLOY FINISHED (marker found)", flush=True)
            return
        if args.until is not None and pct > 0 and pct >= args.until:
            print(f"MILESTONE {args.until:.0f}% REACHED (now {pct:.1f}%)", flush=True)
            return
        if time.time() - last_change > args.stall_exit:
            print(f"STALLED: no log progress for {args.stall_exit:.0f}s", flush=True)
            return
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
