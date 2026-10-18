#!/usr/bin/env bash
# VSCT Lab — install/remove the M4 unattended schedule (cron, all times UTC).
# SUPERSEDED 2026-10-18 — never installed; the official cron entry is
# `30 20 * * * collection/run-day.sh` (see docs/collection-plan.md). Reference only.
#
#   ./m4-schedule.sh install    # write the block (idempotent; keeps other entries)
#   ./m4-schedule.sh show       # print the block
#   ./m4-schedule.sh remove     # remove the block
#
# Jobs:
#   14:00 daily   collect-day.py run --phase confirmatory ...   (collection batch)
#   00:15 daily   daily-archive.sh                              (labels + pull yesterday)
#   18:30 Sat     collect-day.py plan                           (weekly progress report)
#
# Safe to install early: the day runner refuses --phase confirmatory while
# docs/pre-registration.md is still DRAFT / not frozen, so the batch simply
# reports the refusal until the protocol is frozen. Adjust the times to taste;
# the deadline must leave room for 900-s sessions + QC before UTC midnight.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BEGIN="# BEGIN vsct-m4"
END="# END vsct-m4"

BLOCK="$(cat <<EOF
$BEGIN
0 14 * * * cd $HERE && /usr/bin/python3 collect-day.py run --phase confirmatory --max-sessions 6 --deadline 23:00 >> $HERE/logs/batch.log 2>&1
15 0 * * * cd $HERE && ./daily-archive.sh >> $HERE/logs/daily.log 2>&1
30 18 * * 6 cd $HERE && /usr/bin/python3 collect-day.py plan >> $HERE/logs/status.log 2>&1
$END
EOF
)"

case "${1:-}" in
  install)
    mkdir -p "$HERE/logs"
    cur="$(crontab -l 2>/dev/null || true)"
    clean="$(printf '%s\n' "$cur" | sed "/$BEGIN/,/$END/d")"
    printf '%s\n%s\n' "$clean" "$BLOCK" | crontab -
    echo "installed:"
    crontab -l | sed -n "/$BEGIN/,/$END/p"
    ;;
  remove)
    cur="$(crontab -l 2>/dev/null || true)"
    clean="$(printf '%s\n' "$cur" | sed "/$BEGIN/,/$END/d")"
    printf '%s\n' "$clean" | crontab -
    echo "removed."
    ;;
  show)
    crontab -l 2>/dev/null | sed -n "/$BEGIN/,/$END/p" || true
    ;;
  *)
    echo "usage: $0 install|show|remove" >&2
    exit 2
    ;;
esac
