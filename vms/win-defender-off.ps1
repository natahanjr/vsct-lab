# VSCT Lab — tame Windows Defender on win-ep-1 so simulated attacks can execute.
# Lab control: endpoint AV auto-remediation is out of scope for the Wazuh detection
# study; without this, Defender kills attack processes mid-run (Behavior:Win32/UACBypassExp.T!gen).
$ErrorActionPreference = 'Continue'

'===== [1] add lab exclusions (paths + processes):'
try {
  Add-MpPreference -ExclusionPath 'C:\Users\labadmin', 'C:\vsct' -ErrorAction Stop
  'path exclusions: OK'
} catch { 'path exclusions FAILED: ' + $_.Exception.Message }
try {
  Add-MpPreference -ExclusionProcess 'powershell.exe', 'pwsh.exe', 'cmd.exe', 'wmic.exe', 'reg.exe', 'fodhelper.exe', 'conhost.exe' -ErrorAction Stop
  'process exclusions: OK'
} catch { 'process exclusions FAILED: ' + $_.Exception.Message }
try {
  Add-MpPreference -ExclusionExtension '.cmd', '.ps1', '.bat', '.txt' -ErrorAction Stop
  'extension exclusions: OK'
} catch { 'extension exclusions FAILED: ' + $_.Exception.Message }

'===== [2] try disabling real-time / behavior engines:'
try { Set-MpPreference -DisableRealtimeMonitoring $true -ErrorAction Stop; 'DisableRealtimeMonitoring: OK' }
catch { 'DisableRealtimeMonitoring FAILED: ' + $_.Exception.Message }
try { Set-MpPreference -DisableBehaviorMonitoring $true -ErrorAction Stop; 'DisableBehaviorMonitoring: OK' }
catch { 'DisableBehaviorMonitoring FAILED: ' + $_.Exception.Message }
try { Set-MpPreference -DisableScriptScanning $true -ErrorAction Stop; 'DisableScriptScanning: OK' }
catch { 'DisableScriptScanning FAILED: ' + $_.Exception.Message }
try { Set-MpPreference -DisableIOAVProtection $true -ErrorAction Stop; 'DisableIOAVProtection: OK' }
catch { 'DisableIOAVProtection FAILED: ' + $_.Exception.Message }

'===== [3] resulting status:'
Get-MpComputerStatus |
  Select-Object RealTimeProtectionEnabled, BehaviorMonitorEnabled, IoavProtectionEnabled, IsTamperProtected |
  Format-List
'> state:'
(Get-MpPreference) |
  Select-Object DisableRealtimeMonitoring, DisableBehaviorMonitoring, DisableScriptScanning, DisableIOAVProtection |
  Format-List
'> exclusions now:'
'paths:     ' + ((Get-MpPreference).ExclusionPath -join '; ')
'processes: ' + ((Get-MpPreference).ExclusionProcess -join '; ')
'extensions:' + ((Get-MpPreference).ExclusionExtension -join '; ')
