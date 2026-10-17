#!/usr/bin/env python3
"""Pull one day of Wazuh raw archives into a frozen local NDJSON file.

The archives index (`wazuh-archives-4.x-*`) is the immutable source of truth
for every measured event rate; this script keeps the per-day local copy under
`data/raw/YYYY-MM-DD/` (PLAN rule: raw logs pulled daily, never edited).

Output:
  data/raw/YYYY-MM-DD/archives.ndjson.gz   (one {"_id", "doc"} per line)
  data/raw/YYYY-MM-DD/manifest.json        (docs, bytes, sha256, pulled_at)

Usage:
  ./pull-archives.py                          # yesterday (UTC)
  ./pull-archives.py --date 2026-10-17
  ./pull-archives.py --date 2026-10-17 --limit 200 --out /tmp/opencode/pull-test
"""
import argparse
import base64
import datetime as dt
import gzip
import hashlib
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

INDEXER = "https://localhost:9200"
AUTH = "admin:SecretPassword"          # lab-only credentials
PAGE = 5000


def es(method, path, body=None):
    url = f"{INDEXER}/{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Basic " + base64.b64encode(AUTH.encode()).decode())
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(req, context=ctx, timeout=180) as r:
        return json.load(r)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None, help="UTC date YYYY-MM-DD (default: yesterday)")
    ap.add_argument("--out", default=None, help="output dir (default data/raw/<date>)")
    ap.add_argument("--limit", type=int, default=0, help="stop after N docs (smoke tests)")
    args = ap.parse_args()

    if args.date:
        day = args.date
        dt.date.fromisoformat(day)  # validate
    else:
        day = (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()
    index = "wazuh-archives-4.x-" + day.replace("-", ".")
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = args.out or os.path.join(here, "data", "raw", day)

    # open a scroll over the whole day index
    try:
        res = es("POST", f"{index}/_search?scroll=5m",
                 {"size": PAGE, "query": {"match_all": {}}, "sort": ["_doc"]})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"index {index} not found — nothing to pull", file=sys.stderr)
            return 1
        raise

    os.makedirs(outdir, exist_ok=True)
    outfile = os.path.join(outdir, "archives.ndjson.gz")
    sid = res["_scroll_id"]
    total = res["hits"]["total"]["value"]
    written = 0
    print(f"{index}: {total} docs -> {outfile}")

    f = gzip.open(outfile, "wt", encoding="utf-8")
    try:
        while True:
            hits = res["hits"]["hits"]
            for h in hits:
                f.write(json.dumps({"_id": h["_id"], "doc": h["_source"]},
                                   ensure_ascii=False))
                f.write("\n")
                written += 1
                if args.limit and written >= args.limit:
                    break
            print(f"  … {written}/{total}")
            if args.limit and written >= args.limit:
                break
            if not hits:
                break
            res = es("POST", "_search/scroll", {"scroll": "5m", "scroll_id": sid})
            sid = res["_scroll_id"]
    finally:
        f.close()
        try:
            es("DELETE", "_search/scroll", {"scroll_id": [sid]})
        except Exception:
            pass  # context expires on its own

    manifest = {
        "date": day,
        "index": index,
        "docs": written,
        "total_in_index": total,
        "file": os.path.basename(outfile),
        "bytes": os.path.getsize(outfile),
        "sha256": sha256_file(outfile),
        "pulled_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "limit_applied": args.limit or None,
    }
    with open(os.path.join(outdir, "manifest.json"), "w") as mf:
        json.dump(manifest, mf, indent=2)
        mf.write("\n")
    print(f"done: {written} docs, {manifest['bytes']} bytes, sha256 {manifest['sha256'][:16]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
