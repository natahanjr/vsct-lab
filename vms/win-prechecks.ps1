# VSCT Lab — pre-reboot integrity checks on win-ep-1.
$ErrorActionPreference = 'Continue'

'== sshd service:'
Get-CimInstance Win32_Service -Filter "Name='sshd'" | Select-Object Name,State,StartMode,PathName | Format-List

'== OpenSSH locations:'
"  System32\OpenSSH exists : " + (Test-Path 'C:\Windows\System32\OpenSSH')
"  Program Files\OpenSSH   : " + (Test-Path 'C:\Program Files\OpenSSH')
"  sys32 sshd version      : " + (Get-Item 'C:\Windows\System32\OpenSSH\sshd.exe' -ErrorAction SilentlyContinue).VersionInfo.FileVersion
"  progfiles sshd version  : " + (Get-Item 'C:\Program Files\OpenSSH\sshd.exe' -ErrorAction SilentlyContinue).VersionInfo.FileVersion

'== OpenSSH capability state:'
Get-WindowsCapability -Online -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like '*OpenSSH*' } |
    Select-Object Name,State | Format-Table -AutoSize

'== wazuh agent service:'
Get-Service WazuhSvc | Select-Object Name,Status,StartType | Format-List

'== autologon (should be labadmin):'
$wl = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
Get-ItemProperty $wl | Select-Object AutoAdminLogon,DefaultUserName,DefaultDomainName | Format-List
