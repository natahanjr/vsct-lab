#!/usr/bin/env bash
# One-off accelerator for Sun 1 Nov 2026.
#
# Waits for the scheduled cron batch to finish row 39 (state.next_index == 40),
# then runs row 40 (ubuntu-ep-2, high, t1068, K=5) as a manual catch-up row.
# Guards:
#   * refuses to start unless AC is online (unattended runs must not use battery)
#   * refuses to start while another collection run holds the collection lock
#   * exits if row 40 is already recorded (next_index == 41)
#   * gives up after a deadline so it cannot run during the next day's window
#
# State accounting: the extra row belongs to the same scheduled batch as row 39,
# so runs_done is NOT incremented; only next_index moves 40 -> 41.
set -u

cd "$(dirname "$0")/.." || exit 1

TS="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="collection/logs/run-extra-$TS.log"
STATUS="collection/logs/run-extra.status"
DEADLINE=$(( $(date +%s) + 16 * 3600 ))   # ~00:20 EAT, well after the 20:30 batch

log() { echo "[$(date -u +%H:%M:%SZ)] $*" | tee -a "$LOG"; }

state_next() {
  python3 -c "import json;print(json.load(open('collection/state.json'))['next_index'])"
}

ac_online() {
  [ "$(cat /sys/class/power_supply/AC/online 2>/dev/null || echo 0)" = "1" ]
}

log "watcher starting: waiting for row 39 (state.next_index=40) and AC online"

while true; do
  now=$(date +%s)
  if [ "$now" -gt "$DEADLINE" ]; then
    log "DEADLINE exceeded before row 40 could start; exiting"
    echo "deadline" > "$STATUS"
    exit 1
  fi

  next="$(state_next)"
  if [ "$next" = "41" ]; then
    log "row 40 already recorded (next_index=41); nothing to do"
    echo "already-done" > "$STATUS"
    exit 0
  fi

  if [ "$next" = "40" ]; then
    if ! ac_online; then
      log "row 39 done, but AC is offline; waiting for charger"
    elif pgrep -f "collect.py run" >/dev/null 2>&1; then
      log "row 39 done, but a collection process is still active; waiting"
    else
      exec 9>/tmp/vsct-collection.lock
      if flock -n 9; then
        break
      fi
      exec 9>&-
      log "collection lock busy; waiting"
    fi
  fi

  sleep 60
done

log "starting extra row 40: ubuntu-ep-2 high t1068 K=5"
echo "running" > "$STATUS"
timeout 3300 ./collect.py run --endpoint ubuntu-ep-2 --regime high \
  --technique t1068 --reps 5 --duration 900 \
  --note "official collection W3 #40" 2>&1 | tee -a "$LOG"
rc=${PIPESTATUS[0]}

if [ "$rc" -ne 0 ]; then
  log "extra row 40 FAILED rc=$rc; state left unchanged"
  echo "failed rc=$rc" > "$STATUS"
  exit "$rc"
fi

python3 - <<'PY' | tee -a "$LOG"
import json
p = "collection/state.json"
s = json.load(open(p))
if s.get("next_index") == 40:
    s["next_index"] = 41
    json.dump(s, open(p, "w"), indent=2)
    print("state:", s)
else:
    print("state unchanged:", s)
PY

log "pulling raw archives after extra row 40"
./pull-archives.py >>"$LOG" 2>&1
./pull-archives.py --date "$(date -u +%F)" >>"$LOG" 2>&1

log "extra row 40 complete; state next_index=41; log=$LOG"
echo "done" > "$STATUS"
