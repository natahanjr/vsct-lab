# VSCT Lab — check pending-reboot / update-servicing state on win-ep-1.
$ErrorActionPreference = 'Continue'

'== pending reboot markers:'
"  CBS RebootPending   : " + (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')
"  WU  RebootRequired  : " + (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')

'== services:'
Get-Service wuauserv,TrustedInstaller,BITS,WinDefend,SecurityHealthService | Select-Object Name,Status | Format-Table -AutoSize

'== servicing/setup processes:'
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' or Name='TiWorker.exe' or Name='TrustedInstaller.exe' or Name='dism.exe' or Name='wusa.exe' or Name='MsMpEng.exe'" |
    Select-Object ProcessId,Name,CreationDate,@{n='Cmd';e={$_.CommandLine}} | Format-List

'== uptime:'
(Get-CimInstance Win32_OperatingSystem).LastBootUpTime

'== recent servicing events (System log):'
Get-WinEvent -LogName System -MaxEvents 400 -ErrorAction SilentlyContinue |
    Where-Object { $_.ProviderName -match 'WindowsUpdateClient|Servicing|TrustedInstaller|Kernel-Boot' } |
    Select-Object -First 10 TimeCreated,Id,ProviderName,@{n='Msg';e={($_.Message -split "`n")[0]}} |
    Format-Table -AutoSize -Wrap
