#!/usr/bin/env bash
# VSCT lab — pre-run audit health guard (Linux endpoints).
#
# Runs daily on the host ~15 min before the collection cron (and manually
# before any replacement run). Ensures kernel auditing is enabled and the
# targeted vsct_* rules are loaded on both Linux endpoints, restoring them
# if a background event turned auditing off. Root cause of the 2026-10-18
# incident: systemd re-exec after unattended upgrades -> systemd-journald
# cleared the kernel audit flag (see collection/CHANGELOG.md).
#
# Probes benign audit production with a plain `sudo -n true` (a routine
# privileged action, no vsct marker strings involved) and logs everything
# to logs/audit-guard.log.
#
# Usage:  audit-guard.sh          (cron: 15 20 * * *)
# Exit:   0 = healthy or repaired; 1 = could not restore (investigate).
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs
LOG=logs/audit-guard.log
exec >>"$LOG" 2>&1

ts=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
status=0

for host in lab1 lab2; do
  out=$(ssh -o BatchMode=yes -o ConnectTimeout=10 "$host" bash -s 2>&1 <<'REMOTE'
set -u
readenabled() {
  sudo -n auditctl -s 2>/dev/null | sed -n 's/^enabled[[:space:]]*//p' | head -1
}
fix_enabled() {
  enabled=$(readenabled)
  if [ "$enabled" != "1" ]; then
    sudo -n auditctl -e 1 >/dev/null 2>&1
    enabled=$(readenabled)
  fi
}
fix_rules() {
  rules=$(sudo -n auditctl -l 2>/dev/null | grep -c 'vsct_')
  if [ "${rules:-0}" -lt 3 ]; then
    sudo -n augenrules --load >/dev/null 2>&1
    rules=$(sudo -n auditctl -l 2>/dev/null | grep -c 'vsct_')
  fi
}
fix_enabled
fix_rules
fix_enabled
b=$(sudo -n wc -l < /var/log/audit/audit.log 2>/dev/null)
sudo -n true >/dev/null 2>&1
sleep 2
a=$(sudo -n wc -l < /var/log/audit/audit.log 2>/dev/null)
echo "enabled=$enabled rules=$rules lines=${b}->${a}"
REMOTE
)
  echo "[$ts] $host: $out"
  echo "$out" | grep -q 'enabled=1' || status=1
  echo "$out" | grep -q 'rules=3' || status=1
  grow=$(echo "$out" | sed -n 's/.*lines=\([0-9]*\)->\([0-9]*\).*/\1 \2/p')
  if [ -n "$grow" ]; then
    set -- $grow
    [ "$2" -gt "$1" ] 2>/dev/null || status=1
  else
    status=1
  fi
done

echo "[$ts] guard done status=$status"
exit $status
