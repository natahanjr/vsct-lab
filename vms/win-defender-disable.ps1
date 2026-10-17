# VSCT Lab — disable Defender protection engines on win-ep-1 (lab control).
# Requires Tamper Protection to be OFF (toggled in the Windows Security UI).
# NOTE: Set-MpPreference alone does NOT survive a reboot on this build — the
# Real-Time Protection policy keys below make the state persistent. Run at boot
# (via vsct-sshd-keepalive) and after any manual configuration change.
$ErrorActionPreference = 'Continue'

try { Set-MpPreference -DisableRealtimeMonitoring $true -ErrorAction Stop; 'ok   DisableRealtimeMonitoring = true' } catch { 'FAIL DisableRealtimeMonitoring: ' + $_.Exception.Message }
try { Set-MpPreference -DisableBehaviorMonitoring $true -ErrorAction Stop; 'ok   DisableBehaviorMonitoring = true' } catch { 'FAIL DisableBehaviorMonitoring: ' + $_.Exception.Message }
try { Set-MpPreference -DisableScriptScanning $true -ErrorAction Stop; 'ok   DisableScriptScanning = true' } catch { 'FAIL DisableScriptScanning: ' + $_.Exception.Message }
try { Set-MpPreference -DisableIOAVProtection $true -ErrorAction Stop; 'ok   DisableIOAVProtection = true' } catch { 'FAIL DisableIOAVProtection: ' + $_.Exception.Message }
try { Set-MpPreference -DisableBlockAtFirstSeen $true -ErrorAction Stop; 'ok   DisableBlockAtFirstSeen = true' } catch { 'FAIL DisableBlockAtFirstSeen: ' + $_.Exception.Message }
try { Set-MpPreference -MAPSReporting 0 -ErrorAction Stop; 'ok   MAPSReporting = 0 (advanced membership off)' } catch { 'FAIL MAPSReporting: ' + $_.Exception.Message }
try { Set-MpPreference -SubmitSamplesConsent 2 -ErrorAction Stop; 'ok   SubmitSamplesConsent = 2 (never send)' } catch { 'FAIL SubmitSamplesConsent: ' + $_.Exception.Message }

# persistent policy keys (HKLM, honored while Tamper Protection is off)
$rtp = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection'
New-Item -Path $rtp -Force | Out-Null
foreach ($n in 'DisableRealtimeMonitoring', 'DisableBehaviorMonitoring', 'DisableIOAVProtection',
               'DisableScriptScanning', 'DisableBlockAtFirstSeen') {
    New-ItemProperty -Path $rtp -Name $n -Value 1 -PropertyType DWord -Force | Out-Null
}
'ok   policy keys written under ' + $rtp

Start-Sleep -Seconds 4
'===== Get-MpComputerStatus:'
Get-MpComputerStatus |
    Select-Object RealTimeProtectionEnabled, BehaviorMonitorEnabled, IoavProtectionEnabled,
                  IsTamperProtected, AntivirusEnabled, OnAccessProtectionEnabled |
    Format-List
'===== Get-MpPreference:'
(Get-MpPreference) |
    Select-Object DisableRealtimeMonitoring, DisableBehaviorMonitoring, DisableScriptScanning,
                  DisableIOAVProtection, DisableBlockAtFirstSeen |
    Format-List
