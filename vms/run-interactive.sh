#!/usr/bin/env bash
# VSCT Lab — run a PowerShell script as a MEDIUM agent inside the interactive
# session on win-ep-1, fully automated over SSH:
#   interactive task (WIN-EP-1\Administrator, /it) -> runs in session 2 WinSta0
#   -> Start-Process -Credential labadmin -> medium (UAC-filtered) child, same session.
# Usage: run-interactive.sh <local.ps1> [target-ip]
set -euo pipefail
FILE="${1:?usage: run-interactive.sh <local.ps1> [target-ip]}"
TARGET="${2:-192.168.122.31}"
PW="${LABADMIN_PW:-LabAdmin#2026}"
ADMINPW="${ADMIN_PW:-VSCTadm#2026}"
SSH=(sshpass -p "$PW" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 "labadmin@$TARGET")
SCP=(sshpass -p "$PW" scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null)

echo "== uploading agent + interactive launcher"
"${SCP[@]}" "$FILE" "labadmin@$TARGET:C:/Users/labadmin/vsct-it-run.ps1"

TMPL=$(mktemp /tmp/opencode/it-launch.XXXX.ps1)
cat > "$TMPL" <<'LE'
$cred = New-Object System.Management.Automation.PSCredential(
  "$env:COMPUTERNAME\labadmin",
  (ConvertTo-SecureString 'LabAdmin#2026' -AsPlainText -Force))
Start-Process powershell.exe -Credential $cred -Wait -WindowStyle Hidden `
  -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:\Users\labadmin\vsct-it-run.ps1')
'it-run: finished'
LE
"${SCP[@]}" "$TMPL" "labadmin@$TARGET:C:/Users/labadmin/vsct-it-launch.ps1"
rm -f "$TMPL"

printf 'powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Users\\labadmin\\vsct-it-launch.ps1\r\n' > /tmp/opencode/it-run.cmd
"${SCP[@]}" /tmp/opencode/it-run.cmd "labadmin@$TARGET:C:/Users/labadmin/it-run.cmd"

echo "== create + run interactive task (Administrator /it)"
if ! "${SSH[@]}" "schtasks /create /tn vsct-itask /tr C:\\Users\\labadmin\\it-run.cmd /sc once /st 00:00 /f /ru WIN-EP-1\\Administrator /rp $ADMINPW /it"; then
  echo "!! task create FAILED"; exit 1
fi
if ! "${SSH[@]}" 'schtasks /run /tn vsct-itask'; then
  echo "!! task run FAILED"; exit 1
fi

echo "== waiting for task completion (max ~180 s)"
sleep 10
for i in $(seq 1 34); do
  ST=$("${SSH[@]}" 'schtasks /query /tn vsct-itask /fo LIST' 2>/dev/null | tr -d '\r' | awk -F': *' '/^Status:/{print $2}')
  if [ "$ST" = "Ready" ]; then
    echo "   task completed (poll $i)"
    break
  fi
  sleep 5
done
"${SSH[@]}" 'schtasks /delete /tn vsct-itask /f' >/dev/null 2>&1 || true
echo "== runner done"
