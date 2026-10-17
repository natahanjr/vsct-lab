#!/usr/bin/env python3
"""Watch a file being downloaded and report progress.

Usage:
  watch-iso.py --file FILE --total BYTES --until 5     # exit when >= 5%
  watch-iso.py --file FILE --total BYTES --once        # print state and exit
"""
import argparse
import os
import time

ap = argparse.ArgumentParser()
ap.add_argument("--file", required=True)
ap.add_argument("--total", type=float, required=True, help="expected total bytes")
ap.add_argument("--until", type=float, default=None, help="exit when pct >= this")
ap.add_argument("--interval", type=float, default=20)
ap.add_argument("--stall-exit", type=float, default=900, help="exit if no growth for N s")
ap.add_argument("--once", action="store_true")
a = ap.parse_args()


def size():
    try:
        return os.path.getsize(a.file)
    except OSError:
        return 0


def pct(z):
    return 100.0 * z / a.total


if a.once:
    z = size()
    print(f"{pct(z):5.1f}%  ({z/1e9:.2f} / {a.total/1e9:.2f} GB)")
    raise SystemExit(0)

last_change = time.time()
last = -1
while True:
    z = size()
    p = pct(z)
    print(f"[{time.strftime('%H:%M:%S')}] {p:5.1f}%  ({z/1e9:.2f} / {a.total/1e9:.2f} GB)", flush=True)
    if z != last:
        last = z
        last_change = time.time()
    if p >= 99.9:
        print("DOWNLOAD COMPLETE", flush=True)
        raise SystemExit(0)
    if a.until is not None and p >= a.until:
        print(f"MILESTONE {a.until:.0f}% REACHED", flush=True)
        raise SystemExit(0)
    if time.time() - last_change > a.stall_exit:
        print("STALLED: no growth", flush=True)
        raise SystemExit(1)
    time.sleep(a.interval)
