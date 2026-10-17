# VSCT Lab — cost of one powershell child (creation + full run), sequential.
$sw = [System.Diagnostics.Stopwatch]::StartNew()
1..8 | ForEach-Object {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $psi.Arguments = '-NoProfile -NonInteractive -Command "Get-Date | Out-Null; 1 + 1 | Out-Null"'
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    $p.WaitForExit()
    $p.Dispose()
}
'8 sequential PS children: {0:N0} ms total, {1:N0} ms each' -f `
    ($sw.ElapsedMilliseconds), ($sw.ElapsedMilliseconds / 8)
