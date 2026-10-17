# VSCT Lab — benchmark Windows process-spawn mechanisms (what can the emitter reach?)
$ErrorActionPreference = 'Continue'
$n = 25

function Bench($label, $sb, $count) {
    $t = (Measure-Command $sb).TotalSeconds
    '{0,-46} {1,8:N1} ms/call  ({2:N1} spawns/s max)' -f $label, ($t / $count * 1000), ($count / $t)
}

Bench 'A Start-Process -WindowStyle Hidden' {
    1..$n | ForEach-Object { Start-Process -FilePath 'whoami.exe' -WindowStyle Hidden | Out-Null }
} $n

Bench 'B Start-Process plain' {
    1..$n | ForEach-Object { Start-Process -FilePath 'whoami.exe' | Out-Null }
} $n

Bench 'C [Diagnostics.Process]::Start(fn)' {
    1..$n | ForEach-Object { [System.Diagnostics.Process]::Start('C:\Windows\System32\whoami.exe') | Out-Null }
} $n

Bench 'D PSI CreateNoWindow (no redirect)' {
    1..$n | ForEach-Object {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = 'C:\Windows\System32\whoami.exe'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
    }
} $n

Bench 'E PSI CreateNoWindow + redirect both' {
    1..$n | ForEach-Object {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = 'C:\Windows\System32\whoami.exe'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
    }
} $n

$n5 = 8
Bench 'F powershell child via PSI CreateNoWindow' {
    1..$n5 | ForEach-Object {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = 'powershell.exe'
        $psi.Arguments = '-NoProfile -NonInteractive -Command "1 | Out-Null"'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
    }
} $n5

'-- done'
