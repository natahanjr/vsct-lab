# VSCT Lab — report whether the win-ep-1 loadgen is still running (SSH helper).
# CIM queries can be slow or transiently fail under load (measured 2026-10-17),
# so retry before concluding anything; print UNKNOWN rather than a false DONE.
$procs = $null
for ($i = 0; $i -lt 5 -and $null -eq $procs; $i++) {
    try {
        $procs = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction Stop |
                   Where-Object { $_.CommandLine -match 'loadgen\.ps1' })
    } catch {
        Start-Sleep -Seconds 2
    }
}
if ($null -eq $procs) { 'UNKNOWN' }
elseif ($procs.Count -gt 0) { 'RUNNING' }
else { 'DONE' }
