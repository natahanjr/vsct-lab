#!/usr/bin/env python3
"""VSCT Lab benign volume generator (runs on an endpoint VM).

Emits benign events at a controlled rate across three sources:
  syslog  -- `logger -t benign-lab` (1 syslog event per call)
  web     -- HTTP GET to http://127.0.0.1/ (1 access-log event per request)
  sudo    -- `sudo -n /bin/true` (auth.log sudo event)

Usage:
  ./loadgen.py --regime high --duration 600  --out /tmp/benign.csv
  ./loadgen.py --rate 10    --duration 3600 --out /tmp/benign.csv
  ./loadgen.py --rate 0.35  --duration 300 --sudo-share 0 --out /tmp/low2.csv

Regime presets (requested events/sec): low=0.5, medium=10, high=60
Default source mix: syslog=70%, web=20%, sudo=10% (--sudo-share overrides the
sudo share; syslog takes the remainder). The CSV timeline (10-s buckets)
records what was *requested*; the actual ingested eps is always measured later
from the Wazuh archives.
"""
import argparse
import csv
import datetime
import random
import subprocess
import time
import urllib.request

PRESETS = {"low": 0.5, "medium": 10.0, "high": 60.0}
WEIGHTS = {"syslog": 0.70, "web": 0.20, "sudo": 0.10}  # source mix
WEB_SHARE = 0.20


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit_syslog(seq):
    subprocess.run(["logger", "-t", "benign-lab", f"workload item {seq}"], check=False)


def emit_web():
    try:
        urllib.request.urlopen("http://127.0.0.1/", timeout=2).read(64)
        return True
    except Exception:
        return False


def emit_sudo():
    subprocess.run(
        ["sudo", "-n", "/bin/true"],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, help="target events/sec")
    ap.add_argument("--regime", choices=sorted(PRESETS))
    ap.add_argument("--duration", type=float, default=600, help="seconds")
    ap.add_argument("--out", required=True, help="CSV timeline output path")
    ap.add_argument("--seed", type=int, default=20261020)
    ap.add_argument("--sudo-share", type=float, default=WEIGHTS["sudo"],
                    help="share of sudo events in the mix (default 0.10); syslog "
                         "takes the remainder after the fixed 0.20 web share")
    args = ap.parse_args()

    if args.rate is None and args.regime is None:
        ap.error("give --rate or --regime")
    if not 0.0 <= args.sudo_share <= 1.0 - WEB_SHARE:
        ap.error(f"--sudo-share must be within [0, {1.0 - WEB_SHARE:.2f}]")
    rate = args.rate if args.rate is not None else PRESETS[args.regime]
    weights = {
        "syslog": 1.0 - WEB_SHARE - args.sudo_share,
        "web": WEB_SHARE,
        "sudo": args.sudo_share,
    }
    random.seed(args.seed)

    tick = 0.1
    carry = 0.0
    seq = 0
    counts = {"syslog": 0, "web": 0, "sudo": 0, "web_fail": 0}
    prev = dict(counts)
    t0 = time.monotonic()
    next_report = t0 + 10.0

    mix = f"syslog={weights['syslog']:.0%} web={weights['web']:.0%} sudo={weights['sudo']:.0%}"
    print(f"loadgen: requesting {rate} eps for {args.duration:.0f}s ({mix}) -> {args.out}",
          flush=True)
    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["utc", "requested_eps", "emitted", "syslog", "web", "sudo", "web_fail"])
        try:
            while time.monotonic() - t0 < args.duration:
                loop_start = time.monotonic()
                carry += rate * tick
                n = int(carry)
                carry -= n
                for _ in range(n):
                    r = random.random()
                    if r < weights["syslog"]:
                        emit_syslog(seq)
                        counts["syslog"] += 1
                    elif r < weights["syslog"] + weights["web"]:
                        ok = emit_web()
                        counts["web" if ok else "web_fail"] += 1
                    else:
                        emit_sudo()
                        counts["sudo"] += 1
                    seq += 1
                now = time.monotonic()
                if now >= next_report:
                    d = {k: counts[k] - prev[k] for k in counts}
                    emitted = d["syslog"] + d["web"] + d["sudo"]
                    w.writerow(
                        [utc(), rate, emitted, d["syslog"], d["web"], d["sudo"], d["web_fail"]]
                    )
                    f.flush()
                    prev = dict(counts)
                    next_report += 10.0
                time.sleep(max(0.0, tick - (time.monotonic() - loop_start)))
        except KeyboardInterrupt:
            pass
        finally:
            total = counts["syslog"] + counts["web"] + counts["sudo"]
            print(f"loadgen done: emitted {total} events "
                  f"(syslog={counts['syslog']} web={counts['web']} sudo={counts['sudo']} "
                  f"web_fail={counts['web_fail']})", flush=True)


if __name__ == "__main__":
    main()
