# VSCT Lab — probe the exact Start-Process patterns used by loadgen.ps1.
$ErrorActionPreference = 'Continue'

'-- E: whoami with EMPTY -ArgumentList @()'
try { Start-Process -FilePath 'whoami.exe' -ArgumentList @() -WindowStyle Hidden -ErrorAction Stop | Out-Null; 'E ok' }
catch { 'E ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- F: cmd.exe with @(/c, ver)'
try { Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'ver') -WindowStyle Hidden -ErrorAction Stop | Out-Null; 'F ok' }
catch { 'F ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- G: powershell with the loadgen $psArgs'
$psArgs = @('-NoProfile', '-Command', 'Get-Date | Out-Null; 1 + 1 | Out-Null')
try { Start-Process -FilePath 'powershell.exe' -ArgumentList $psArgs -WindowStyle Hidden -ErrorAction Stop | Out-Null; 'G ok' }
catch { 'G ERR: ' + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }

'-- H: emulate the loadgen array-of-hashtables lookup + call'
$procCmds = @(
  @{ exe = 'whoami.exe';   args = @() },
  @{ exe = 'hostname.exe'; args = @() },
  @{ exe = 'cmd.exe';      args = @('/c', 'ver') }
)
$rand = [System.Random]::new(20261020)
for ($i = 0; $i -lt 6; $i++) {
    $p = $procCmds[$rand.Next($procCmds.Count)]
    try { Start-Process -FilePath $p.exe -ArgumentList $p.args -WindowStyle Hidden -ErrorAction Stop | Out-Null; "H[$i] ok  $($p.exe)" }
    catch { "H[$i] ERR $($p.exe): " + $_.Exception.GetType().FullName + ' | ' + $_.Exception.Message }
}
Start-Sleep -Seconds 2
'-- done'
