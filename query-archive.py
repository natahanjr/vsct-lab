#!/usr/bin/env python3
"""Query the Wazuh archives index from the host (read-only diagnostics).

Examples:
  ./query-archive.py --agent ubuntu-ep-2 --from 2026-10-17T16:25:00Z \
      --to 2026-10-17T16:33:00Z --marker vsct_finance
  ./query-archive.py --agent ubuntu-ep-2 --from ... --to ... \
      --marker backup-helper --mode full_log --size 3

--mode any      : query_string (searches the indexed fields; keys, acct, ...)
--mode full_log : match_phrase on raw full_log (works for any raw text marker)
"""
import argparse
import base64
import json
import ssl
import sys
import urllib.request

URL = "https://localhost:9200/wazuh-archives-*/_search"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    ap.add_argument("--from", dest="t0", required=True)
    ap.add_argument("--to", dest="t1", required=True)
    ap.add_argument("--marker", required=True)
    ap.add_argument("--mode", choices=["any", "full_log"], default="any")
    ap.add_argument("--size", type=int, default=3)
    a = ap.parse_args()

    q = ({"match_phrase": {"full_log": a.marker}} if a.mode == "full_log"
         else {"query_string": {"query": a.marker}})
    body = {
        "size": a.size,
        "track_total_hits": True,
        "sort": [{"@timestamp": "asc"}],
        "_source": ["@timestamp", "location", "full_log"],
        "query": {"bool": {"filter": [
            {"term": {"agent.name": a.agent}},
            {"range": {"@timestamp": {"gte": a.t0, "lte": a.t1}}},
            q,
        ]}},
    }

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Basic " + base64.b64encode(b"admin:SecretPassword").decode()})
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        d = json.load(r)

    total = d["hits"]["total"]["value"]
    print(f"{a.agent} {a.t0}..{a.t1}  marker={a.marker!r} [{a.mode}]: {total} hits")
    for h in d["hits"]["hits"]:
        src = h["_source"]
        fl = (src.get("full_log") or "").replace("\n", " ")
        print("-", src.get("@timestamp", "")[11:23], src.get("location"), "|", fl[:160])
    return 0 if total > 0 else 2


if __name__ == "__main__":
    sys.exit(main())
