#!/usr/bin/env python3
"""Set capture_verified=true for the given exec_ids in labels/executions.jsonl.

Usage (on attack-runner):  python3 mark-verified.py EXEC_ID [EXEC_ID ...]
"""
import json
import os
import sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels", "executions.jsonl")

ids = set(sys.argv[1:])
if not ids:
    sys.exit("usage: mark-verified.py EXEC_ID [EXEC_ID ...]")

recs = [json.loads(l) for l in open(P) if l.strip()]
n = 0
for r in recs:
    if r.get("exec_id") in ids:
        r["capture_verified"] = True
        n += 1

with open(P, "w") as f:
    for r in recs:
        f.write(json.dumps(r) + "\n")

print(f"updated {n}/{len(ids)} record(s)")
