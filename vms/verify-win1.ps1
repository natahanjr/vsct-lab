# VSCT Lab — win-ep-1 bring-up verification (runs ON the Windows endpoint).
# Deployed by vms/verify-win1.sh (host-side). Prints a full readiness report.
$ErrorActionPreference = 'Continue'

"== host / user: $env:COMPUTERNAME / $(whoami)"
""
"== integrity level (expect: Medium for the split-token labadmin):"
whoami /groups | Select-String -Pattern 'Mandatory' | ForEach-Object { $_.Line.Trim() }
""
"== time (UTC): " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss')
""
"== audit policy:"
auditpol /get /subcategory:"Process Creation" | Select-String -Pattern 'Process Creation'
auditpol /get /subcategory:"Logon" | Select-String -Pattern 'Logon'
""
"== services:"
Get-Service sshd, WazuhSvc -ErrorAction SilentlyContinue |
  Format-Table -AutoSize Name, Status, StartType
""
"== agent event channels:"
(Select-String -Path 'C:\Program Files (x86)\ossec-agent\ossec.conf' -Pattern '<location>' -ErrorAction SilentlyContinue).Line.Trim() | Sort-Object -Unique
""
"== IPv4 addresses:"
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object InterfaceAlias -notlike '*Loopback*' |
  Format-Table -AutoSize InterfaceAlias, IPAddress
""
"== bait file:"
Get-Item C:\vsct\protected\secret.txt -ErrorAction SilentlyContinue |
  Select-Object FullName, Length | Format-List
(Get-Acl C:\vsct\protected\secret.txt -ErrorAction SilentlyContinue).Access |
  Select-Object IdentityReference, FileSystemRights | Format-Table -AutoSize
""
"== medium-integrity read attempt of secret.txt (expect: denied):"
try {
  Get-Content C:\vsct\protected\secret.txt -ErrorAction Stop | Out-Null
  'READ SUCCEEDED (unexpected at medium integrity — check the session token)'
} catch {
  'blocked: ' + $_.Exception.Message
}
""
"== setup log tail:"
Get-Content C:\vsct\setup.log -Tail 10 -ErrorAction SilentlyContinue
""
"== manager reachability:"
foreach ($p in 1514, 1515) {
  $r = Test-NetConnection -ComputerName 192.168.122.1 -Port $p -WarningAction SilentlyContinue
  'port {0}: {1}' -f $p, $r.TcpTestSucceeded
}
""
"== done."
