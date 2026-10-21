#!/usr/bin/env bash
# One-shot F2 live-attack demo during official collection batch #8.
# Scheduled (cron) for 2026-10-22 20:25 EAT; bounded to 70 minutes.
# Additive only: reads wazuh-alerts-* (read-only), scores into vsct-enriched-*.
set -u
cd /home/haaraphel/vsct-lab || exit 1
PY=/home/haaraphel/.venvs/vsct-analysis/bin/python
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="/home/haaraphel/vsct-lab/pipeline/out/live-demo-$STAMP"
mkdir -p "$OUT"
echo "[$(date -u +%FT%TZ)] start (pid $$) -> $OUT"

# 70 min cap for both; the service flushes its open 60 s buckets on SIGTERM.
CAP=${DEMO_SECONDS:-4200}
timeout "$CAP" "$PY" pipeline/service.py \
    --artifacts pipeline/artifacts/dev-C4 \
    --writeback --idle-exit 0 \
    --out "$OUT/enriched.ndjson" > "$OUT/service.log" 2>&1 &
SVC=$!

timeout "$CAP" "$PY" pipeline/indexer_poller.py \
    --minutes 10 --follow --poll-seconds 10 \
    > "$OUT/poller.log" 2>&1 &
POL=$!

echo "[$(date -u +%FT%TZ)] service=$SVC poller=$POL"
wait "$POL" 2>/dev/null || true

# Drain anything the poller published last, then stop the service cleanly.
sleep 10
kill -TERM "$SVC" 2>/dev/null || true
wait "$SVC" 2>/dev/null || true

echo "[$(date -u +%FT%TZ)] done"
echo "== service tail =="; tail -4 "$OUT/service.log" 2>/dev/null || true
echo "== poller tail =="; tail -3 "$OUT/poller.log" 2>/dev/null || true
echo "== enriched indices =="
curl -k -s -u admin:SecretPassword \
  "https://localhost:9200/_cat/indices/vsct-enriched-*?h=index,docs.count" \
  | tail -5 || true
