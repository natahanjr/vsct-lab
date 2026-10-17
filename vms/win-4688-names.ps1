# VSCT Lab - identify who created processes in a UTC window (4688 by image name).
param(
    [Parameter(Mandatory = $true)][string]$Start,
    [Parameter(Mandatory = $true)][string]$End
)
$s = [datetime]::Parse($Start).ToUniversalTime()
$e = [datetime]::Parse($End).ToUniversalTime()
$ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'Security'; Id = 4688; StartTime = $s; EndTime = $e } -ErrorAction SilentlyContinue)
'4688 count in window: ' + $ev.Count
$ev | ForEach-Object { $_.Properties[5].Value } | Group-Object |
    Sort-Object Count -Descending | Select-Object -First 15 |
    ForEach-Object { '  {0,5} x {1}' -f $_.Count, $_.Name }
