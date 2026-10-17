# VSCT Lab — list powershell processes with command lines (debug helper).
$procs = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"
if (-not $procs) {
    'no powershell processes'
} else {
    $procs | Select-Object ProcessId, CreationDate, CommandLine | Format-List
}
