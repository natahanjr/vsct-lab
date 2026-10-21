#!/usr/bin/env python3
"""Poll real Wazuh alerts from the indexer into the VSCT Redis stream (F2).

This is the ingestion half of the *live* path: it reads documents from the
**actual** ``wazuh-alerts-*`` indices produced by the Wazuh manager (no
dataset files, no labels), maps them to the pipeline record shape, and
publishes them to ``vsct:alerts``.  It is read-only against the indexer; the
write-back target is a separate ``vsct-enriched-*`` index.

    # one-shot: the last 30 minutes of real alerts
    python pipeline/indexer_poller.py --minutes 30 --once

    # follow mode: poll every 10 s (the service bucket-close adds ~60 s)
    python pipeline/indexer_poller.py --minutes 5 --follow --poll-seconds 10
"""
from __future__ import annotations

import argparse
import base64
import json
import ssl
import sys
import time
import urllib.request
from datetime import datetime, timezone

URL = "https://localhost:9200"
AUTH = "admin:SecretPassword"
STREAM = "vsct:alerts"


def _iso_ms(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)


def _req(path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        URL + path, data=data, method="POST" if data else "GET",
        headers={"Content-Type": "application/json",
                 "Authorization": "Basic " +
                 base64.b64encode(AUTH.encode()).decode()})
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
        return json.loads(r.read())


def fetch(gte_iso: str, size: int = 500) -> list[dict]:
    q = {
        "size": size,
        "sort": [{"@timestamp": {"order": "asc"}}],
        "query": {"range": {"@timestamp": {"gte": gte_iso}}},
    }
    res = _req("/wazuh-alerts-*/_search?ignore_unavailable=true", q)
    out = []
    for hit in res.get("hits", {}).get("hits", []):
        s = hit["_source"]
        rule = s.get("rule") or {}
        agent = s.get("agent") or {}
        dec = s.get("decoder") or {}
        out.append({
            "doc_id": hit["_id"],
            "ts_epoch_ms": _iso_ms(s["@timestamp"]),
            "wazuh_ts": s["@timestamp"],
            "agent": agent.get("name") or "unknown",
            "decoder": dec.get("name"),
            "location": s.get("location"),
            "rule_id": rule.get("id"),
            "rule_level": rule.get("level"),
            "rule_groups": rule.get("groups") or [],
            "full_log": s.get("full_log") or s.get("message") or "",
            "manager": (s.get("manager") or {}).get("name"),
            "data": s.get("data"),
            # live alerts carry no collection labels by construction
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--minutes", type=float, default=30.0,
                    help="how far back the first fetch goes")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--follow", action="store_true")
    ap.add_argument("--poll-seconds", type=float, default=10.0)
    ap.add_argument("--size", type=int, default=500)
    ap.add_argument("--rate", type=float, default=0.0)
    ap.add_argument("--redis-url", default="redis://127.0.0.1:6379/0")
    ap.add_argument("--stream", default=STREAM)
    args = ap.parse_args()

    import redis
    r = redis.Redis.from_url(args.redis_url, decode_responses=True)
    seen: set[str] = set()
    start = time.time() - args.minutes * 60
    last_iso = datetime.fromtimestamp(start, tz=timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")
    published = 0
    t0 = time.time()
    print(f"polling {STREAM} since {last_iso} "
          f"(follow={args.follow}, poll={args.poll_seconds}s)", flush=True)

    while True:
        alerts = fetch(last_iso, args.size)
        new = [a for a in alerts if a["doc_id"] not in seen]
        for a in new:
            seen.add(a["doc_id"])
            a["published_ms"] = time.time() * 1000.0
            r.xadd(args.stream, {"rec": json.dumps(a, sort_keys=True)},
                   maxlen=200000, approximate=True)
            published += 1
            if args.rate > 0 and published % 50 == 0:
                target = published / args.rate
                spent = time.time() - t0
                if spent < target:
                    time.sleep(target - spent)
        if alerts:
            last_iso = alerts[-1]["wazuh_ts"]
        print(f"fetched {len(alerts)} | new {len(new)} | total {published}",
              flush=True)
        if args.once:
            break
        if not args.follow:
            break
        time.sleep(args.poll_seconds)
    print(f"published {published} real Wazuh alerts to {args.stream}",
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
