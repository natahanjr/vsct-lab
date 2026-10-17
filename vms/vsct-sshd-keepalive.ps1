# VSCT Lab — boot keepalive for win-ep-1 (runs at system start as SYSTEM).
#  1) start sshd / WazuhSvc if the boot left them stopped
#  2) re-apply the Defender lab control (Set-MpPreference reset by Windows at boot;
#     the policy keys make it persistent, this refreshes the live state)
if ((Get-Service sshd).Status -ne 'Running') { Start-Service sshd }
if ((Get-Service WazuhSvc).Status -ne 'Running') { Start-Service WazuhSvc }
try { & 'C:\Users\labadmin\win-defender-disable.ps1' | Out-Null } catch { }
