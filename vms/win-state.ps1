# VSCT Lab — win-ep-1 state check (deployed via scp, run over SSH).
$ErrorActionPreference = 'Continue'
'== WazuhSvc / sshd:'
Get-Service WazuhSvc, sshd -ErrorAction SilentlyContinue |
  Format-Table -AutoSize Name, Status
'== agent log tail:'
Get-Content 'C:\Program Files (x86)\ossec-agent\ossec.log' -Tail 15 -ErrorAction SilentlyContinue
'== payload proof:'
if (Test-Path 'C:\Users\labadmin\vsct-payload-proof.txt') {
  Get-Content 'C:\Users\labadmin\vsct-payload-proof.txt'
} else {
  'proof MISSING'
}
'== fodhelper running: ' + ((Get-Process fodhelper -ErrorAction SilentlyContinue) -ne $null)
'== hijack key exists: ' + (Test-Path 'HKCU:\Software\Classes\ms-settings')
'== utc now: ' + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss')
