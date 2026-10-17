# VSCT Lab — diagnose the fodhelper launch kill (runs over SSH on win-ep-1).
$ErrorActionPreference = 'Continue'

'===== Defender status:'
Get-MpComputerStatus -ErrorAction SilentlyContinue |
  Select-Object AMRunningMode, RealTimeProtectionEnabled, AntivirusEnabled, IsTamperProtected |
  Format-List

'===== Defender ASR rules (id -> action):'
$p = Get-MpPreference -ErrorAction SilentlyContinue
for ($i = 0; $i -lt $p.AttackSurfaceReductionRules_Ids.Count; $i++) {
  '  ' + $p.AttackSurfaceReductionRules_Ids[$i] + ' -> ' + $p.AttackSurfaceReductionRules_Actions[$i]
}

'===== Defender operational log (last 20):'
Get-WinEvent -LogName 'Microsoft-Windows-Windows Defender/Operational' -MaxEvents 20 -ErrorAction SilentlyContinue |
  Select-Object @{n='Time';e={$_.TimeCreated.ToString('HH:mm:ss')}}, Id,
                @{n='Msg';e={($_.Message -split "`n")[0]}} |
  Format-Table -AutoSize | Out-String -Width 250

'===== Application log error/warning (last 15):'
Get-WinEvent -FilterHashtable @{LogName='Application'; Level=1,2,3} -MaxEvents 15 -ErrorAction SilentlyContinue |
  Select-Object @{n='Time';e={$_.TimeCreated.ToString('HH:mm:ss')}}, Id, ProviderName,
                @{n='Msg';e={($_.Message -split "`n")[0]}} |
  Format-Table -AutoSize | Out-String -Width 250

'===== AppInfo + related services:'
Get-Service AppInfo, DsmSvc, SecurityHealthService -ErrorAction SilentlyContinue |
  Format-Table -AutoSize Name, Status, StartType

'===== task-test.txt:'
Get-Item 'C:\Users\labadmin\task-test.txt' -ErrorAction SilentlyContinue |
  Select-Object Length, LastWriteTime | Format-List

'===== fodhelper binary info:'
Get-Item 'C:\Windows\System32\fodhelper.exe' -ErrorAction SilentlyContinue |
  Select-Object Length, LastWriteTime | Format-List
(Get-Item 'C:\Windows\System32\fodhelper.exe' -ErrorAction SilentlyContinue).VersionInfo |
  Select-Object FileVersion, ProductVersion | Format-List
