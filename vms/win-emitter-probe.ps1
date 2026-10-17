# VSCT Lab — emitter-context probe (why does Start-Process fail over SSH?)
$ErrorActionPreference = 'Continue'

'-- A: Start-Process -WindowStyle Hidden (current implementation)'
try { Start-Process -FilePath 'whoami.exe' -WindowStyle Hidden -ErrorAction Stop | Out-Null; 'A ok' }
catch { 'A ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- B: Start-Process plain'
try { Start-Process -FilePath 'whoami.exe' -ErrorAction Stop | Out-Null; 'B ok' }
catch { 'B ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- C: [Diagnostics.Process]::Start (CreateProcess path)'
try { [System.Diagnostics.Process]::Start('C:\Windows\System32\whoami.exe') | Out-Null; 'C ok' }
catch { 'C ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- D: cmd /c via ProcessStartInfo'
try {
    $pi = New-Object System.Diagnostics.ProcessStartInfo
    $pi.FileName = 'C:\Windows\System32\cmd.exe'
    $pi.Arguments = '/c echo probe-D'
    $pi.UseShellExecute = $false
    $pi.CreateNoWindow = $true
    [System.Diagnostics.Process]::Start($pi) | Out-Null
    'D ok'
} catch { 'D ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

Start-Sleep -Seconds 2
'-- done'
