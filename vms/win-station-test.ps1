# VSCT Lab — report execution context: integrity, session, window station.
$ErrorActionPreference = 'Continue'
$out = 'C:\Users\labadmin\station-test.txt'
Remove-Item $out -ErrorAction SilentlyContinue

'== context of this process:' | Out-File $out -Encoding ascii
'user: ' + (whoami) | Out-File $out -Append -Encoding ascii
(whoami /groups | Select-String 'Mandatory Label').Line | Out-File $out -Append -Encoding ascii
(whoami /groups | Select-String 'BUILTIN\\Administrators').Line | Out-File $out -Append -Encoding ascii
'session: ' + (Get-Process -Id $PID).SessionId | Out-File $out -Append -Encoding ascii
'userInteractive: ' + [Environment]::UserInteractive | Out-File $out -Append -Encoding ascii

try {
  Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class WS {
  [DllImport("user32.dll")] public static extern IntPtr GetProcessWindowStation();
  [DllImport("user32.dll", CharSet=CharSet.Unicode)]
  public static extern bool GetUserObjectInformation(IntPtr h, int i, StringBuilder p, int n, out int len);
}
'@ -ErrorAction Stop | Out-Null
  $sb = New-Object System.Text.StringBuilder 256
  $len = 0
  [void][WS]::GetUserObjectInformation([WS]::GetProcessWindowStation(), 2, $sb, 256, [ref]$len)
  'windowStation: ' + $sb.ToString() | Out-File $out -Append -Encoding ascii
} catch {
  'windowStation: ERR ' + $_.Exception.Message | Out-File $out -Append -Encoding ascii
}
'== done' | Out-File $out -Append -Encoding ascii
