# VSCT Lab — precondition probe for T1548.002 on win-ep-1.
# The SSH session runs high-integrity (OpenSSH/admin behavior). A UAC-bypass
# experiment needs a *medium* (split-token) context, so this checks whether a
# secondary logon of labadmin via Start-Process -Credential yields the filtered
# token (the standard UAC-limited admin session).
$ErrorActionPreference = 'Continue'
$out = 'C:\Users\labadmin\medium-test.txt'
Remove-Item $out -ErrorAction SilentlyContinue

$cred = New-Object System.Management.Automation.PSCredential(
  "$env:COMPUTERNAME\labadmin",
  (ConvertTo-SecureString 'LabAdmin#2026' -AsPlainText -Force))

Start-Process -FilePath 'powershell.exe' -Credential $cred -Wait -WindowStyle Hidden `
  -ArgumentList @('-NoProfile', '-Command', "whoami /groups | Out-File -Encoding ascii '$out'")

Start-Sleep -Seconds 1
'== secondary-logon child token:'
if (Test-Path $out) {
  Get-Content $out | Select-String -Pattern 'Mandatory Label|Administrators group'
} else {
  'no output file — child did not run'
}
