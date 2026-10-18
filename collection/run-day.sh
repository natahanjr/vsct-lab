#!/usr/bin/env bash
# VSCT official collection — daily driver (PLAN rule: unattended daily batches).
#
# Processes the next n sessions from collection/week-plan.tsv, sized so the
# 45-session schedule completes over ~21 runs (ceil pacing; self-correcting if
# a run is missed), then pulls the day's raw archives into data/raw/.
#
# Weeks: rows 1-15 = collection week 1, 16-30 = week 2, 31-45 = week 3 (TEST
# week — analysis code must be frozen before session #31; see
# docs/collection-plan.md).
#
# Usage: collection/run-day.sh [--dry-run]
set -u
cd "$(dirname "$0")/.." || exit 1

DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1

PLAN="collection/week-plan.tsv"
STATE="collection/state.json"
LOGDIR="collection/logs"
mkdir -p "$LOGDIR"
TS="$(date -u +%Y-%m-%dT%H%M%SZ)"
LOG="$LOGDIR/run-$TS.log"

# single instance
exec 9>/tmp/vsct-collection.lock
flock -n 9 || { echo "another collection run is active"; exit 3; }

TOTAL=$(($(wc -l < "$PLAN") - 1))
RUNS=$(python3 -c "import json;print(json.load(open('$STATE'))['runs_done'])")
NEXT=$(python3 -c "import json;print(json.load(open('$STATE'))['next_index'])")
REMAIN=$((TOTAL - NEXT + 1))
if [ "$REMAIN" -le 0 ]; then echo "schedule complete ($TOTAL/$TOTAL)"; exit 0; fi
LEFT=$((21 - RUNS)); [ "$LEFT" -lt 1 ] && LEFT=1
N=$(( (REMAIN + LEFT - 1) / LEFT )); [ "$N" -lt 1 ] && N=1
[ "$N" -gt "$REMAIN" ] && N=$REMAIN

log() { echo "[$(date -u +%H:%M:%SZ)] $*" | tee -a "$LOG"; }

log "run starting: runs_done=$RUNS next_index=$NEXT total=$TOTAL n=$N dry=$DRY"
FAIL=0
for i in $(seq "$NEXT" $((NEXT + N - 1))); do
  row=$(awk -F'\t' -v idx="$i" 'NR>1 && $1==idx {print; exit}' "$PLAN")
  [ -z "$row" ] && { log "ERROR: no row for idx $i"; FAIL=1; break; }
  W=$(echo "$row" | cut -f2); EP=$(echo "$row" | cut -f3); REG=$(echo "$row" | cut -f4)
  TECH=$(echo "$row" | cut -f5); K=$(echo "$row" | cut -f6)
  if [ "$DRY" = 1 ]; then
    log "DRY session #$i W$W: $EP $REG $TECH K=$K"
    ./collect.py run --endpoint "$EP" --regime "$REG" --technique "$TECH" \
      --reps "$K" --duration 900 --note "dry-run" --dry-run 2>&1 | sed 's/^/    /' | tee -a "$LOG"
  else
    log "session #$i W$W: $EP $REG $TECH K=$K -> start"
    timeout 3300 ./collect.py run --endpoint "$EP" --regime "$REG" --technique "$TECH" \
      --reps "$K" --duration 900 --note "official collection W$W #$i" 2>&1 | tee -a "$LOG"
    rc=${PIPESTATUS[0]}
    log "session #$i rc=$rc"
    [ "$rc" -ne 0 ] && FAIL=1
    sleep 30
  fi
done

if [ "$DRY" = 0 ]; then
  log "pulling raw archives (yesterday catch-up + today) ..."
  ./pull-archives.py >>"$LOG" 2>&1
  ./pull-archives.py --date "$(date -u +%F)" >>"$LOG" 2>&1
  RUNS=$((RUNS+1)); NEXT=$((NEXT+N))
  python3 - "$STATE" "$RUNS" "$NEXT" <<'EOF'
import json, sys
state, runs, nxt = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
s = json.load(open(state)); s["runs_done"] = runs; s["next_index"] = nxt
json.dump(s, open(state, "w"), indent=2)
print("state:", s)
EOF
  log "run complete: runs_done=$RUNS next_index=$NEXT fail=$FAIL"
fi
exit "$FAIL"
