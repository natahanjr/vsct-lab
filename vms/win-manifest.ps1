# VSCT Lab — read embedded application manifests of candidate binaries on win-ep-1
# and report requestedExecutionLevel / uiAccess / autoElevate for each.
$ErrorActionPreference = 'Continue'

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class ManifestReader {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryEx(string lpFileName, IntPtr hFile, uint dwFlags);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern IntPtr FindResource(IntPtr hModule, IntPtr lpName, IntPtr lpType);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern IntPtr LoadResource(IntPtr hModule, IntPtr hResInfo);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern IntPtr LockResource(IntPtr hResData);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern uint SizeofResource(IntPtr hModule, IntPtr hResInfo);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern bool FreeLibrary(IntPtr hModule);

  public static string Get(string path) {
    const uint LOAD_LIBRARY_AS_DATAFILE = 0x2;
    IntPtr h = LoadLibraryEx(path, IntPtr.Zero, LOAD_LIBRARY_AS_DATAFILE);
    if (h == IntPtr.Zero) return "LOAD_FAIL";
    try {
      IntPtr res = FindResource(h, (IntPtr)1, (IntPtr)24); // RT_MANIFEST id 1
      if (res == IntPtr.Zero) res = FindResource(h, (IntPtr)2, (IntPtr)24);
      if (res == IntPtr.Zero) return "NO_MANIFEST";
      IntPtr loaded = LoadResource(h, res);
      IntPtr ptr = LockResource(loaded);
      uint size = SizeofResource(h, res);
      byte[] buf = new byte[size];
      Marshal.Copy(ptr, buf, 0, (int)size);
      return Encoding.UTF8.GetString(buf);
    } finally { FreeLibrary(h); }
  }
}
'@ -ErrorAction Stop | Out-Null

$candidates = @(
  'fodhelper.exe', 'computerdefaults.exe', 'sdclt.exe', 'slui.exe', 'msra.exe',
  'wsreset.exe', 'changepk.exe', 'infdefaultinstall.exe', 'runonce.exe', 'dccw.exe',
  'DevicePairingWizard.exe', 'control.exe', 'taskmgr.exe', 'ie4uinit.exe', 'utilman.exe'
)

'{0,-24} {1,-22} {2,-9} {3,-11}' -f 'binary', 'requestedLevel', 'uiAccess', 'autoElevate'
'{0,-24} {1,-22} {2,-9} {3,-11}' -f ('-' * 24), ('-' * 22), ('-' * 9), ('-' * 11)
foreach ($c in $candidates) {
  $p = 'C:\Windows\System32\' + $c
  if (-not (Test-Path $p)) { '{0,-24} {1}' -f $c, 'MISSING'; continue }
  try {
    $xml = [ManifestReader]::Get($p)
    if ($xml -in @('NO_MANIFEST', 'LOAD_FAIL')) { '{0,-24} {1}' -f $c, $xml; continue }
    $level = '?'; $ui = 'false'; $ae = 'false'
    $m = [regex]::Match($xml, '<requestedExecutionLevel[^>]*level="([^"]+)"')
    if ($m.Success) { $level = $m.Groups[1].Value }
    if ($xml -match 'uiAccess="true"') { $ui = 'true' }
    if ($xml -match '<autoElevate>\s*true\s*</autoElevate>') { $ae = 'true' }
    '{0,-24} {1,-22} {2,-9} {3,-11}' -f $c, $level, $ui, $ae
  } catch {
    '{0,-24} {1}' -f $c, ('ERR: ' + $_.Exception.Message)
  }
}
