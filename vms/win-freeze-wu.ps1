# VSCT Lab — freeze Windows Update on win-ep-1 (persistent across reboots).
#
# Why: the 2026-10-18 servicing cycle cleared labadmin autologon (runbook
# failure mode #4) and made the #8 session fail. Freeze WU for the remainder
# of the collection window; the host-side guard (collection/audit-guard.sh)
# verifies this state daily. Restore after collection ends.
#
# Run via SSH as labadmin:  powershell -NoProfile -ExecutionPolicy Bypass -File win-freeze-wu.ps1
$ErrorActionPreference = 'Continue'

'== stop + disable update services'
foreach ($svc in 'wuauserv', 'bits', 'UsoSvc') {
  sc.exe config $svc start= disabled | Out-Null
  sc.exe stop $svc | Out-Null
}
# TrustedInstaller only runs during servicing; best effort (DACL may deny).
sc.exe config TrustedInstaller start= disabled | Out-Null

'== WaaSMedicSvc (Update Medic re-enabler) via registry — sc is denied'
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc' -Name Start -Value 4 -Type DWord

'== policy NoAutoUpdate=1'
$p = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU'
New-Item -Path $p -Force | Out-Null
Set-ItemProperty $p -Name NoAutoUpdate -Value 1 -Type DWord

'== disable update scheduled tasks (best effort; some are ACL-protected)'
foreach ($tp in '\Microsoft\Windows\UpdateOrchestrator', '\Microsoft\Windows\WindowsUpdate', '\Microsoft\Windows\WaaSMedic') {
  Get-ScheduledTask -TaskPath "$tp\" -ErrorAction SilentlyContinue | ForEach-Object {
    try { Disable-ScheduledTask -TaskName $_.TaskName -TaskPath $_.TaskPath | Out-Null }
    catch { "  kept enabled (protected): $($_.TaskPath)$($_.TaskName)" }
  }
}

'== final state:'
Get-Service wuauserv, bits, TrustedInstaller, UsoSvc, WaaSMedicSvc | Format-Table Name, Status, StartType -AutoSize
'== policy:'
Get-ItemProperty $p | Select-Object NoAutoUpdate | Format-List
'== freeze done'
