# VSCT Lab — inspect what Windows Defender detected/remediated on win-ep-1.
$ErrorActionPreference = 'Continue'

'===== Get-MpThreatDetection (recent 10):'
Get-MpThreatDetection -ErrorAction SilentlyContinue |
  Sort-Object InitialDetectionTime -Descending | Select-Object -First 10 |
  Format-List InitialDetectionTime, LastThreatStatusChangeTime, ThreatID, ThreatStatusID,
              ActionSuccess, ProcessName, CurrentThreatExecutionStatusID, Resources

'===== Get-MpThreat:'
Get-MpThreat -ErrorAction SilentlyContinue |
  Format-List ThreatName, ThreatID, SeverityID, IsActive, Resources

'===== Defender log 1116/1117/1006/1007/1015 (last 12 events):'
Get-WinEvent -LogName 'Microsoft-Windows-Windows Defender/Operational' -MaxEvents 80 -ErrorAction SilentlyContinue |
  Where-Object { $_.Id -in 1116, 1117, 1006, 1007, 1015 } | Select-Object -First 12 |
  ForEach-Object { '----- ' + $_.TimeCreated.ToUniversalTime().ToString('HH:mm:ss') + '  id=' + $_.Id + "`n" + $_.Message }

'===== Current exclusion configuration:'
$p = Get-MpPreference
'ExclusionPath:  ' + ($p.ExclusionPath -join '; ')
'ExclusionProcess: ' + ($p.ExclusionProcess -join '; ')
'ExclusionExtension: ' + ($p.ExclusionExtension -join '; ')
