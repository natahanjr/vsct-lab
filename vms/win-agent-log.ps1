# VSCT Lab - agent log tail + warnings + relevant config (diagnostics).
$log = 'C:\Program Files (x86)\ossec-agent\ossec.log'
'== last 25 log lines:'
Get-Content $log -Tail 25
'== last 15 WARNING/ERROR lines:'
Select-String -Path $log -Pattern 'WARNING|ERROR' -ErrorAction SilentlyContinue | Select-Object -Last 15 | ForEach-Object { $_.Line }
'== config: buffer / eventchannel / eps settings:'
Select-String -Path 'C:\Program Files (x86)\ossec-agent\ossec.conf' -Pattern 'buffer|eventchannel|eps|<length>|batch' -ErrorAction SilentlyContinue | ForEach-Object { '  ' + $_.Line.Trim() }
