#!/usr/bin/env bash
# VSCT Lab — sync ground-truth labels from the attack-runner to the host repo.
# Kept as a utility for the official flow: does the verification workflow's
# `scp executions.jsonl` step atomically (temp -> validate -> move) and also
# pulls the runner's exec-logs.
#
# Copies (never edits): runner ~/attacks/labels/{executions.jsonl,exec-logs/}
#   -> host labels/.
# Safe to run any time; the runner copy remains the write-once source. Writes
# label files atomically: temp file -> JSON validation -> move (a failed sync
# never corrupts the host copy).
set -euo pipefail
cd "$(dirname "$0")"
ALIAS="${VSCT_RUNNER:-attack}"

mkdir -p labels/exec-logs

scp -q "$ALIAS:~/attacks/labels/executions.jsonl" labels/executions.jsonl.new
python3 - <<'PY'
import json
n = 0
with open("labels/executions.jsonl.new", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            json.loads(line)
            n += 1
if n == 0:
    raise SystemExit("runner labels file is empty — refusing to overwrite host copy")
print(f"runner labels ok: {n} records")
PY
mv labels/executions.jsonl.new labels/executions.jsonl

if scp -q "$ALIAS:~/attacks/labels/exec-logs/*" labels/exec-logs/ 2>/dev/null; then
  echo "exec-logs synced: $(ls labels/exec-logs | wc -l) files on host"
else
  echo "note: exec-logs sync skipped (no files on runner?)"
fi
echo "labels synced: $(wc -l < labels/executions.jsonl) executions"
