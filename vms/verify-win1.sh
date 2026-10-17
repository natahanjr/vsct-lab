#!/usr/bin/env bash
# VSCT Lab — run the win-ep-1 bring-up verification from the host.
# Usage: bash vms/verify-win1.sh
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
IP=192.168.122.31
PW='LabAdmin#2026'
SSHOPTS=(-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8)

echo "== ping (informational only; Windows may block ICMP):"
ping -c 2 -W 2 "$IP" >/dev/null 2>&1 && echo "reachable" || echo "no ICMP response (proceeding)"

echo "== deploying checker + running report:"
if sshpass -p "$PW" scp "${SSHOPTS[@]}" "$HERE/verify-win1.ps1" \
     "labadmin@$IP:C:/Users/labadmin/vsct-verify.ps1" 2>/dev/null; then
  sshpass -p "$PW" ssh "${SSHOPTS[@]}" "labadmin@$IP" \
    'powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\vsct-verify.ps1'
else
  echo "scp failed — piping script over ssh instead"
  sshpass -p "$PW" ssh "${SSHOPTS[@]}" "labadmin@$IP" \
    'powershell -NoProfile -ExecutionPolicy Bypass -Command -' < "$HERE/verify-win1.ps1" \
    || { echo "both transfer paths failed"; exit 1; }
fi
