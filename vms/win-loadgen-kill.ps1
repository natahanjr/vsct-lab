# VSCT Lab — stop any running loadgen.ps1 process on win-ep-1.
# Same CIM retry hardening as the status helper; fails loud (KILL-UNKNOWN)
# instead of silently reporting "none running".
$procs = $null
for ($i = 0; $i -lt 5 -and $null -eq $procs; $i++) {
    try {
        $procs = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction Stop |
                   Where-Object { $_.CommandLine -match 'loadgen\.ps1' })
    } catch {
        Start-Sleep -Seconds 2
    }
}
if ($null -eq $procs) {
    'KILL-UNKNOWN'
    exit 1
}
if ($procs.Count -gt 0) {
    foreach ($p in $procs) {
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        "killed $($p.ProcessId)"
    }
} else {
    'none running'
}
