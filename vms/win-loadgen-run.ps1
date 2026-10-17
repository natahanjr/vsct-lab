# VSCT Lab — start the benign loadgen detached on win-ep-1 (called over SSH).
#
# OPENSSH JOB-OBJECT GOTCHA (measured 2026-10-17): processes started with
# Start-Process inside an ssh session are killed when the session closes
# (sshd places them in a job object). v3 creates the child via
# Win32_Process.Create (parent = WmiPrvSE) so it runs OUTSIDE the ssh job,
# redirects output with cmd.exe, and verifies startup by waiting for the CSV.
# Prints "LG-STARTED <utc> pid=<n>" or "LG-FAILED ..." + child stderr tail.
param(
    [Parameter(Mandatory = $true)][ValidateSet('low', 'medium', 'high')][string]$Regime,
    [int]$Duration = 900,
    [string]$Out = 'C:\Users\labadmin\loadgen-session.csv',
    [string]$Log = 'C:\Users\labadmin\loadgen-session.log',
    [double]$ProcShare = 0.95,
    [double]$Rate = 0
)
$ErrorActionPreference = 'Stop'
$err = $Log -replace '\.log$', '.err.log'
$inv = [System.Globalization.CultureInfo]::InvariantCulture

# stale files must not fake a successful start
Remove-Item $Out, $Log, $err -ErrorAction SilentlyContinue

$rateArg = ''
if ($Rate -gt 0) { $rateArg = '-Rate ' + [string]::Format($inv, '{0}', $Rate) }
$inner = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\labadmin\loadgen.ps1" ' +
         "-Regime $Regime $rateArg -Duration $Duration -Out ""$Out"" -ProcShare " +
         [string]::Format($inv, '{0}', $ProcShare)
$cmdline = 'cmd.exe /c ' + $inner + ' > "' + $Log + '" 2> "' + $err + '"'

$res = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmdline }
if ($res.ReturnValue -ne 0 -or -not $res.ProcessId) {
    'LG-FAILED wmi-return=' + $res.ReturnValue
    exit 1
}
$childPid = $res.ProcessId

$deadline = (Get-Date).AddSeconds(30)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    if (Test-Path $Out) { $ok = $true; break }
}
if ($ok) {
    'LG-STARTED ' + (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') + " pid=$childPid"
} else {
    'LG-FAILED pid=' + $childPid + ' (no CSV after 30s)'
    if (Test-Path $err) { '--- stderr tail:'; Get-Content $err -Tail 15 }
    exit 1
}
