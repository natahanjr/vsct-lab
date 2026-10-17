#!/usr/bin/env python3
"""Measure *actual* event volume from the Wazuh raw archives.

The generator (loadgen.py) only *requests* a rate; the truth for every
calibration run and every experiment window comes from this: counted docs in
`wazuh-archives-4.x-*` between two UTC timestamps, optionally per log source.

Examples:
  ./measure.py --agent ubuntu-ep-1 --from 2026-10-17T14:40:00Z --to 2026-10-17T14:42:00Z
  ./measure.py --agent ubuntu-ep-1 --from ... --to ... --by-location

Auth: indexer admin basic auth (lab-only credentials), self-signed TLS accepted.
"""
import argparse
import base64
import datetime as dt
import json
import ssl
import sys
import urllib.request

INDEXER = "https://localhost:9200"
AUTH = "admin:SecretPassword"          # lab-only credentials
INDEX = "wazuh-archives-4.x-*"


def parse_ts(s):
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc)


def search(body):
    url = f"{INDEXER}/{INDEX}/_search"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Basic " + base64.b64encode(AUTH.encode()).decode())
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, help="agent name, e.g. ubuntu-ep-1")
    ap.add_argument("--from", dest="start", required=True, help="UTC, e.g. 2026-10-17T14:40:00Z")
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--by-location", action="store_true", help="break the count down by log source")
    args = ap.parse_args()

    t0, t1 = parse_ts(args.start), parse_ts(args.end)
    span = (t1 - t0).total_seconds()
    if span <= 0:
        sys.exit("--to must be after --from")

    body = {
        "size": 0,
        "track_total_hits": True,
        "query": {"bool": {"filter": [
            {"match": {"agent.name": args.agent}},
            {"range": {"@timestamp": {"gte": args.start, "lte": args.end}}},
        ]}},
        "aggs": {"loc": {"terms": {"field": "location", "size": 50}}},
    }
    res = search(body)
    total = res["hits"]["total"]["value"]
    eps = total / span
    print(f"{args.agent}  {args.start} .. {args.end}  ({span:.0f}s)")
    print(f"  total events : {total}")
    print(f"  actual eps   : {eps:.2f}")
    if args.by_location:
        print("  by source:")
        for b in res["aggregations"]["loc"]["buckets"]:
            print(f"    {b['key']:<42} {b['doc_count']:>6}")


if __name__ == "__main__":
    main()
