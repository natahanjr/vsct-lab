#!/usr/bin/env bash
# VSCT Lab — upload a PowerShell script and run it in a MEDIUM (UAC-filtered)
# context on a Windows endpoint via secondary logon from a HIGH SSH session.
# Usage: run-medium.sh <local.ps1> [target-ip]
set -euo pipefail
FILE="${1:?usage: run-medium.sh <local.ps1> [target-ip]}"
TARGET="${2:-192.168.122.31}"
PW="${LABADMIN_PW:-LabAdmin#2026}"
SSH=(sshpass -p "$PW" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 "labadmin@$TARGET")
SCP=(sshpass -p "$PW" scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null)

TMPL=$(mktemp /tmp/opencode/med-launch.XXXX.ps1)
cat > "$TMPL" <<'LE'
$cred = New-Object System.Management.Automation.PSCredential(
  "$env:COMPUTERNAME\labadmin",
  (ConvertTo-SecureString 'LabAdmin#2026' -AsPlainText -Force))
Start-Process powershell.exe -Credential $cred -Wait -WindowStyle Hidden `
  -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:\Users\labadmin\vsct-med-run.ps1')
'med-run: finished'
LE

echo "== uploading medium-run payload + launcher"
"${SCP[@]}" "$FILE" "labadmin@$TARGET:C:/Users/labadmin/vsct-med-run.ps1"
"${SCP[@]}" "$TMPL" "labadmin@$TARGET:C:/Users/labadmin/vsct-med-launch.ps1"
rm -f "$TMPL"

echo "== running in medium context (secondary logon)"
"${SSH[@]}" 'powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\vsct-med-launch.ps1'
