#!/usr/bin/env bash
# VSCT Lab — daily archive job (M4).
# SUPERSEDED 2026-10-18 — official collection pulls archives inside
# collection/run-day.sh (see docs/collection-plan.md). Reference only.
#
#   1) sync ground-truth labels from the attack-runner (never blocks the pull)
#   2) pull yesterday's (UTC) Wazuh archives into data/raw/<date>/ as a frozen
#      NDJSON.gz + sha256 manifest (PLAN rule: raw logs pulled daily, never edited)
#
# Cron: 15 0 * * *  cd ~/vsct-lab && ./daily-archive.sh >> logs/daily.log 2>&1
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs
echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) daily-archive start"

if ! ./sync-labels.sh; then
  echo "WARN: label sync failed (continuing to archive pull)"
fi

./pull-archives.py
rc=$?

echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) daily-archive done (pull rc=$rc)"
exit "$rc"
