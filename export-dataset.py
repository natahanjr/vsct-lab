#!/usr/bin/env python3
"""Export the frozen raw archives as browsable CSVs (derived view, read-only).

Reads  data/raw/YYYY-MM-DD/archives.ndjson.gz  and writes

  data/exports/events-YYYY-MM-DD.csv    one row per event (log truncated,
                                        unless flagged -> full log kept)
  data/exports/attacks-YYYY-MM-DD.csv   only attack-evidenced rows (full log)

Attack labelling — the `evidence` column carries two independent signals:
  marker:<m>   the event contains attack-evidence marker m
               (mirrors collection/verify-day.py MARKERS; plus vsct_conf,
               the /tmp/backup.conf write key of the t1068 chain)
  window:<t>   the event falls inside an rc=0 execution window of technique
               t, padded -10 s / +30 s (the pre-registered verify padding)

Raw files are never modified — exports are derived and regenerable anytime:

  ./export-dataset.py                  # every day under data/raw/
  ./export-dataset.py --date 2026-10-18
  ./export-dataset.py --out /tmp/opencode/exports --max-log 200

Stdlib only.  Open the CSVs in LibreOffice Calc / pandas / any spreadsheet.
"""
import argparse
import bisect
import csv
import datetime as dt
import gzip
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(HERE, "data", "raw")
DEFAULT_OUT = os.path.join(HERE, "data", "exports")
EXECUTIONS = os.path.join(HERE, "labels", "executions.jsonl")

# attack-evidence marker substrings (matched case-insensitively) -> technique
MARKERS = {
    "vsct_finance": "t1548_003",
    "vsct_suid": "t1068",
    "backup-helper": "t1068",
    "vsct_conf": "t1068-chain",
    "svc-backup": "t1078",
    "vsct-uac-agent": "t1548_002",
    "vsct-payload.cmd": "t1548_002",
    "fodhelper": "t1548_002",
}

COLS = ["ts_utc", "agent", "attack", "technique", "evidence",
        "rule_id", "rule_level", "rule_desc", "decoder", "location", "log"]

CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def clean_log(s):
    # \x1d (audit record separator) -> readable marker; drop other controls
    return CTRL.sub(" ", s.replace("\x1d", " || "))


def load_windows():
    """rc=0 execution windows per host: {host: (intervals, starts)}."""
    per_host = defaultdict(list)
    if os.path.exists(EXECUTIONS):
        with open(EXECUTIONS) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if (r.get("params") or {}).get("rc", 0) != 0:
                    continue
                s, e = parse_ts(r.get("start_utc")), parse_ts(r.get("end_utc"))
                if not s or not e:
                    continue
                per_host[(r.get("host") or "").lower()].append(
                    (s - dt.timedelta(seconds=10),
                     e + dt.timedelta(seconds=30),
                     r.get("technique", "")))
    out = {}
    for host, iv in per_host.items():
        iv.sort(key=lambda x: x[0])
        out[host] = (iv, [x[0] for x in iv])
    return out


def window_hit(windows, host, ts_raw):
    w = windows.get(host)
    if not w:
        return None
    ts = parse_ts(ts_raw)
    if ts is None:
        return None
    iv, starts = w
    i = bisect.bisect_right(starts, ts) - 1
    for k in (i, i - 1):
        if 0 <= k < len(iv) and iv[k][0] <= ts <= iv[k][1]:
            return iv[k][2]
    return None


def export_day(day, outdir, max_log, windows):
    gz = os.path.join(RAW_DIR, day, "archives.ndjson.gz")
    if not os.path.exists(gz):
        print(f"skip {day}: no archives.ndjson.gz")
        return 0, 0
    out_ev = os.path.join(outdir, f"events-{day}.csv")
    out_at = os.path.join(outdir, f"attacks-{day}.csv")
    n = n_att = 0
    per_ev = defaultdict(int)
    with gzip.open(gz, "rt", encoding="utf-8", errors="replace") as f, \
         open(out_ev, "w", newline="", encoding="utf-8") as fe, \
         open(out_at, "w", newline="", encoding="utf-8") as fa:
        we, wa = csv.writer(fe), csv.writer(fa)
        we.writerow(COLS)
        wa.writerow(COLS)
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            doc = rec.get("doc", rec)
            ts_raw = doc.get("@timestamp") or doc.get("timestamp") or ""
            agent = (doc.get("agent") or {}).get("name", "")
            rule = doc.get("rule") or {}
            dec = (doc.get("decoder") or {}).get("name", "")
            loc = doc.get("location", "")
            log = clean_log(doc.get("full_log") or "")
            low = line.lower()
            mk = next((m for m in MARKERS if m in low), None)
            evidence = tech = ""
            if mk:
                tech, evidence = MARKERS[mk], f"marker:{mk}"
            else:
                hit = window_hit(windows, agent.lower(), ts_raw)
                if hit:
                    tech, evidence = hit, f"window:{hit}"
            flagged = bool(evidence)
            if not flagged and max_log > 0 and len(log) > max_log:
                log = log[:max_log] + " …"
            row = [ts_raw, agent, 1 if flagged else 0, tech, evidence,
                   rule.get("id", ""), rule.get("level", ""), rule.get("description", ""),
                   dec, loc, log]
            we.writerow(row)
            if flagged:
                wa.writerow(row)
                n_att += 1
                per_ev[evidence] += 1
            n += 1
    print(f"{day}: {n:,} events -> {out_ev} ({os.path.getsize(out_ev) / 1e6:.1f} MB)")
    if n_att:
        det = ", ".join(f"{k}={v}" for k, v in sorted(per_ev.items()))
        print(f"   flagged: {n_att:,}  ({det})")
    else:
        print("   flagged: 0")
    print(f"   attack-evidenced rows -> {out_at} ({os.path.getsize(out_at) / 1e6:.1f} MB)")
    return n, n_att


def main():
    ap = argparse.ArgumentParser(
        description="Export raw archives as browsable CSVs (derived view).",
        epilog="raw files are never modified; exports are regenerable.")
    ap.add_argument("--date", action="append",
                    help="YYYY-MM-DD (repeatable); default: all days under data/raw")
    ap.add_argument("--out", default=DEFAULT_OUT,
                    help=f"output directory (default: {DEFAULT_OUT})")
    ap.add_argument("--max-log", type=int, default=300,
                    help="truncate non-attack logs to N chars (0 = never; default 300)")
    a = ap.parse_args()
    if not os.path.isdir(RAW_DIR):
        sys.exit(f"no raw data found at {RAW_DIR}")
    os.makedirs(a.out, exist_ok=True)
    if a.date:
        days = a.date
    else:
        days = sorted(d for d in os.listdir(RAW_DIR)
                      if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)
                      and os.path.isdir(os.path.join(RAW_DIR, d)))
    if not days:
        sys.exit("no days to export")
    windows = load_windows()
    tot = tot_a = 0
    for day in days:
        n, na = export_day(day, a.out, a.max_log, windows)
        tot += n
        tot_a += na
    print(f"\ntotal: {tot:,} events, {tot_a:,} attack-evidenced rows "
          f"across {len(days)} day(s) -> {a.out}")


if __name__ == "__main__":
    main()
