#!/usr/bin/env bash
# VSCT Lab — run a PowerShell script as a MEDIUM interactive agent on win-ep-1
# by creating a scheduled task AS labadmin (interactive token => UAC-filtered
# medium integrity, WinSta0). Requires the labadmin console session (autologon
# is configured). Usage: run-labadmin-task.sh <local.ps1> [target-ip]
set -euo pipefail
FILE="${1:?usage: run-labadmin-task.sh <local.ps1> [target-ip]}"
TARGET="${2:-192.168.122.31}"
PW="${LABADMIN_PW:-LabAdmin#2026}"
SSH=(sshpass -p "$PW" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 "labadmin@$TARGET")
SCP=(sshpass -p "$PW" scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null)

echo "== uploading agent as vsct-it-run.ps1"
"${SCP[@]}" "$FILE" "labadmin@$TARGET:C:/Users/labadmin/vsct-it-run.ps1"

echo "== create + run interactive task (labadmin, self, no password)"
"${SSH[@]}" 'schtasks /create /tn vsct-itask /tr "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\vsct-it-run.ps1" /sc once /st 00:00 /f'
"${SSH[@]}" 'schtasks /run /tn vsct-itask'

echo "== waiting for task completion (max ~200 s)"
sleep 12
for i in $(seq 1 38); do
  ST=$("${SSH[@]}" 'schtasks /query /tn vsct-itask /fo LIST' 2>/dev/null | tr -d '\r' | awk -F': *' '/^Status:/{print $2}')
  if [ "$ST" = "Ready" ] && [ "$i" -ge 2 ]; then
    echo "   task completed (poll $i)"
    break
  fi
  sleep 5
done
"${SSH[@]}" 'schtasks /delete /tn vsct-itask /f' >/dev/null 2>&1 || true
echo "== runner done"
