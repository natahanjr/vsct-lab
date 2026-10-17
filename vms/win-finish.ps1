# VSCT Lab — post-install completion for win-ep-1 (runs over SSH as labadmin).
# The SSH session is high-integrity for administrators (documented OpenSSH
# behavior), so privileged operations work without elevation prompts.
$ErrorActionPreference = 'Continue'
$agent = 'C:\Program Files (x86)\ossec-agent'
$keys = Join-Path $agent 'client.keys'
$conf = Join-Path $agent 'ossec.conf'

'== services:'
Get-Service sshd, WazuhSvc -ErrorAction SilentlyContinue |
  Format-Table -AutoSize Name, Status, StartType

'== agent registration:'
if (Test-Path $keys) {
  $k = (Get-Content $keys -Raw).Trim()
  if ($k) {
    'client.keys: ' + $k
  } else {
    'client.keys EMPTY — running agent-auth'
    & (Join-Path $agent 'agent-auth.exe') -m 192.168.122.1
  }
} else {
  'client.keys missing — agent not installed?'
}

'== extra event channels:'
if (Test-Path $conf) {
  $c = Get-Content $conf -Raw
  $add = ''
  if ($c -notmatch 'OpenSSH/Operational') {
    $add += '<localfile><location>OpenSSH/Operational</location><log_format>eventchannel</log_format></localfile>' + "`r`n"
  }
  if ($c -notmatch 'PowerShell/Operational') {
    $add += '<localfile><location>PowerShell/Operational</location><log_format>eventchannel</log_format></localfile>' + "`r`n"
  }
  if ($add -ne '') {
    Set-Content -Path $conf -Value ($c -replace '</ossec_config>', ($add + '</ossec_config>'))
    'ossec.conf extended'
    Get-Service WazuhSvc -ErrorAction SilentlyContinue | Restart-Service -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
  } else {
    'channels already present'
  }
} else {
  'ossec.conf missing'
}

'== audit policy fix (User Account Management):'
auditpol /set /subcategory:"User Account Management" /success:enable /failure:enable 2>&1 |
  Out-String | Write-Host

'== audit policy snapshot:'
auditpol /get /category:* 2>$null |
  Select-String -Pattern 'Process Creation|^  Logon|User Account Management'

'== final status:'
Get-Service WazuhSvc -ErrorAction SilentlyContinue | Format-Table -AutoSize Name, Status
if (Test-Path $keys) { 'client.keys length: ' + (Get-Item $keys).Length }
