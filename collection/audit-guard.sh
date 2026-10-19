#!/usr/bin/env bash
# VSCT lab — pre-run audit health guard (Linux endpoints + Windows endpoint).
#
# Runs daily on the host ~15 min before the collection cron (and manually
# before any replacement run). Ensures:
#   lab1/lab2   kernel auditing enabled + vsct_* rules loaded (restores if a
#               background event turned auditing off; root cause of the
#               2026-10-18 incident: systemd re-exec after unattended upgrades
#               -> systemd-journald cleared the kernel audit flag), plus a
#               benign audit-production probe (`sudo -n true`).
#   win-ep-1    autologon intact (servicing cleared it 2026-10-18), labadmin
#               console session Active, agent/sshd running, Windows Update
#               frozen (re-freezes if a service flipped; BITS reverts to
#               Automatic on boot — known quirk), Defender off.
#
# Logs everything to logs/audit-guard.log.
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

# --- Windows endpoint: session + update-freeze + defender (self-healing) ---
wout=$(ssh -o BatchMode=yes -o ConnectTimeout=10 win1 'powershell -NoProfile -ExecutionPolicy Bypass -Command -' 2>&1 <<'WINREMOTE'
$ErrorActionPreference = 'Continue'
$issues = @()

$p = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
$w = Get-ItemProperty $p
$fix = $false
if ("$($w.AutoAdminLogon)" -ne '1') { Set-ItemProperty $p -Name AutoAdminLogon -Value '1' -Type String; $fix = $true }
if (-not $w.DefaultPassword) { Set-ItemProperty $p -Name DefaultPassword -Value 'LabAdmin#2026' -Type String; $fix = $true }
$w = Get-ItemProperty $p
if ("$($w.AutoAdminLogon)" -eq '1' -and $w.DefaultPassword) { $al = '1' } else { $al = '0' }
if ($fix) { $issues += 'autologon' }

$sess = 'none'
if (& quser 2>$null | Select-String -SimpleMatch 'labadmin') { $sess = 'Active' }

$ws = "$((Get-Service WazuhSvc).Status)"
if ($ws -ne 'Running') {
  Start-Service WazuhSvc -ErrorAction SilentlyContinue
  $ws = "$((Get-Service WazuhSvc).Status)"
  if ($ws -eq 'Running') { $issues += 'wazuh-start' }
}
$ssh = "$((Get-Service sshd).Status)"

$need = $false
foreach ($svc in 'wuauserv', 'bits', 'UsoSvc', 'WaaSMedicSvc') {
  $s = Get-Service $svc
  if ("$($s.StartType)" -ne 'Disabled' -or "$($s.Status)" -ne 'Stopped') { $need = $true }
}
if ($need) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\win-freeze-wu.ps1 | Out-Null
  $issues += 'wu-refrozen'
}
$wu = 'ok'
foreach ($svc in 'wuauserv', 'bits', 'UsoSvc', 'WaaSMedicSvc') {
  if ("$((Get-Service $svc).StartType)" -ne 'Disabled') { $wu = 'bad' }
}

$d = Get-MpComputerStatus
if ($d.RealTimeProtectionEnabled) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\win-defender-disable.ps1 | Out-Null
  $issues += 'defender'
  $d = Get-MpComputerStatus
}
if ($d.RealTimeProtectionEnabled) { $def = 'bad' } else { $def = 'ok' }

$rep = 'none'
if ($issues.Count -gt 0) { $rep = ($issues -join '+') }
"session=$sess autologon=$al wazuh=$ws sshd=$ssh wusvc=$wu def=$def repaired=$rep"
WINREMOTE
)
wout=$(printf '%s' "$wout" | tr -d '\r')
echo "[$ts] win1: $wout"
echo "$wout" | grep -q 'session=Active' || status=1
echo "$wout" | grep -q 'autologon=1' || status=1
echo "$wout" | grep -q 'wazuh=Running' || status=1
echo "$wout" | grep -q 'sshd=Running' || status=1
echo "$wout" | grep -q 'wusvc=ok' || status=1
echo "$wout" | grep -q 'def=ok' || status=1

echo "[$ts] guard done status=$status"
exit $status
