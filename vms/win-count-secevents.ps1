# VSCT Lab — count Security-log events in a UTC window (pipeline diagnostics).
param(
    [Parameter(Mandatory = $true)][string]$Start,
    [Parameter(Mandatory = $true)][string]$End
)
$s = [datetime]::Parse($Start).ToUniversalTime()
$e = [datetime]::Parse($End).ToUniversalTime()
$ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'Security'; StartTime = $s; EndTime = $e } -ErrorAction SilentlyContinue)
'security-log events in window: ' + $ev.Count
$ev | Group-Object Id | Sort-Object { [int]$_.Name } | ForEach-Object { '  id ' + $_.Name + ' x' + $_.Count }
