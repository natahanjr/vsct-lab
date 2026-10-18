#!/usr/bin/env python3
"""Verify the day's collection executions against the Wazuh archives.

Scans labels/collections.jsonl for session records selected by --since or
--last, then for every execution queries the archives for the technique's
expected markers over [t0 - 10 s, t1 + 30 s] (pre-registered padding).

Usage:
  collection/verify-day.py --since 2026-10-18T02:00:00Z
  collection/verify-day.py --last 3
"""
import argparse
import base64
import datetime as dt
import json
import os
import ssl
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
URL = "https://localhost:9200/wazuh-archives-*/_search"
AUTH = base64.b64encode(b"admin:SecretPassword").decode()

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# technique -> [(marker, mode)] expected in the execution window
MARKERS = {
    "t1548_003": [("vsct_finance", "any"), ("vsct_finance", "full_log")],
    "t1068":     [("vsct_suid", "any"), ("backup-helper", "full_log")],
    "t1078":     [("svc-backup", "any")],
    "t1548_002": [("vsct-uac-agent", "full_log"),
                  ("vsct-payload.cmd", "full_log"),
                  ("fodhelper.exe", "full_log")],
}


def es_count(agent, t0, t1, marker, mode):
    q = ({"match_phrase": {"full_log": marker}} if mode == "full_log"
         else {"query_string": {"query": marker}})
    body = {"size": 0, "track_total_hits": True,
            "query": {"bool": {"filter": [
                {"term": {"agent.name": agent}},
                {"range": {"@timestamp": {"gte": t0, "lte": t1}}},
                q]}}}
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Basic " + AUTH})
    with urllib.request.urlopen(req, context=CTX, timeout=60) as r:
        return json.load(r)["hits"]["total"]["value"]


def pad(t, sec):
    tt = dt.datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    return (tt + dt.timedelta(seconds=sec)).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="ISO UTC; include sessions with start_utc >= this")
    ap.add_argument("--last", type=int, help="include only the last N session records")
    a = ap.parse_args()
    if not a.since and not a.last:
        sys.exit("usage: --since ISO | --last N")

    recs = [json.loads(l) for l in
            open(os.path.join(ROOT, "labels/collections.jsonl")) if l.strip()]
    if a.last:
        recs = recs[-a.last:]
    else:
        recs = [r for r in recs if r["start_utc"] >= a.since]

    n_exec = 0
    for r in recs:
        qc = r.get("qc", {})
        print(f"== {r['session_id']}  regime={r['regime']} technique={r['technique']} "
              f"agent={r['agent']}  qc={qc.get('measured_eps')} ok={qc.get('stratum_ok')}")
        for e in r["executions"]:
            t0, t1 = pad(e["t0"], -10), pad(e["t1"], 30)
            hits = []
            for marker, mode in MARKERS.get(r["technique"], []):
                try:
                    c = es_count(r["agent"], t0, t1, marker, mode)
                except Exception as ex:  # noqa: BLE001
                    c = f"ERR({ex})"
                hits.append(f"{marker}[{mode}]={c}")
            print(f"   {e['exec_id']} rc={e['rc']}  " + "  ".join(hits))
            n_exec += 1
    print(f"\nchecked {n_exec} execution(s) in {len(recs)} session(s)")


if __name__ == "__main__":
    main()
