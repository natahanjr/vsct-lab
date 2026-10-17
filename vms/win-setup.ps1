# VSCT Lab — first-logon setup for win-ep-1 (idempotent; log: C:\vsct\setup.log)
# Runs from the UNATTEND CD via FirstLogonCommands, in the auto-logon session of
# the built-in Administrator (full token, no UAC filtering) so privileged steps
# work unattended. labadmin stays a UAC split-token admin (the T1548.002 target).
# Post-boot fragility + repairs: see vms/win-ep-1-runbook.md.

$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force -Path C:\vsct | Out-Null
Start-Transcript -Path C:\vsct\setup.log -Append
Write-Host "== VSCT win-ep-1 setup starting $(Get-Date -Format o)"

# --- 1. static IP .31 on the active adapter ----------------------------------
$nic = Get-NetAdapter | Where-Object { $_.Status -eq "Up" } | Select-Object -First 1
if ($nic) {
    $already = Get-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
               Where-Object { $_.IPAddress -eq "192.168.122.31" }
    if (-not $already) {
        Remove-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 -Confirm:$false -ErrorAction SilentlyContinue
        Remove-NetRoute -InterfaceIndex $nic.ifIndex -Confirm:$false -ErrorAction SilentlyContinue
        New-NetIPAddress -InterfaceIndex $nic.ifIndex -IPAddress 192.168.122.31 -PrefixLength 24 -DefaultGateway 192.168.122.1 | Out-Null
        Set-DnsClientServerAddress -InterfaceIndex $nic.ifIndex -ServerAddresses 192.168.122.1,1.1.1.1
    }
    # the default profile after a fresh install is Public; the lab wants Private
    # (inbound sshd rule semantics + consistent profile across reboots)
    Set-NetConnectionProfile -InterfaceIndex $nic.ifIndex -NetworkCategory Private -ErrorAction SilentlyContinue
}
ipconfig | Out-String | Write-Host

# --- 2. clock ----------------------------------------------------------------
Set-TimeZone -Id "UTC"
w32tm /resync /force 2>$null

# --- 3. auditing (process creation with command line, logon, account mgmt) ---
auditpol /set /subcategory:"Process Creation" /success:enable
auditpol /set /subcategory:"Logon" /success:enable /failure:enable
auditpol /set /subcategory:"User Account Management" /success:enable /failure:enable
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System\Audit" /v ProcessCreationIncludeCmdLine_Enabled /t REG_DWORD /d 1 /f
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging" /v EnableScriptBlockLogging /t REG_DWORD /d 1 /f

# --- 4. OpenSSH server -------------------------------------------------------
# Known reboot gotcha (2026-10-17): the capability finalization can delete the
# pre-existing sshd service and fail to re-register it — always ensure the
# service object exists before configuring it. Repairs: vms/win-ep-1-runbook.md.
$cap = Get-WindowsCapability -Online -Name "OpenSSH.Server*"
if ($cap.State -ne "Installed") {
    Add-WindowsCapability -Online -Name $cap.Name | Out-Null
}
if (-not (Get-Service sshd -ErrorAction SilentlyContinue)) {
    New-Service -Name sshd -BinaryPathName "$env:SystemRoot\System32\OpenSSH\sshd.exe" -StartupType Automatic | Out-Null
}
try { Set-Service -Name sshd -StartupType Automatic } catch { Write-Host "sshd Set-Service: $($_.Exception.Message)" }
try { Start-Service sshd -ErrorAction SilentlyContinue } catch { Write-Host "sshd Start-Service: $($_.Exception.Message)" }
if (-not (Get-NetFirewallRule -Name "vsct-sshd" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name "vsct-sshd" -DisplayName "VSCT OpenSSH" -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 | Out-Null
}

# --- 5. Wazuh agent ----------------------------------------------------------
$ossecConf = "C:\Program Files (x86)\ossec-agent\ossec.conf"
if (-not (Test-Path $ossecConf)) {
    $msi = "C:\vsct\wazuh-agent.msi"
    if (-not (Test-Path $msi)) {
        Invoke-WebRequest -UseBasicParsing -Uri "https://packages.wazuh.com/4.x/windows/wazuh-agent-4.14.9-1.msi" -OutFile $msi
    }
    $msiArgs = "/i `"$msi`" /q WAZUH_MANAGER=`"192.168.122.1`" WAZUH_AGENT_NAME=`"win-ep-1`""
    Start-Process msiexec.exe -ArgumentList $msiArgs -Wait
    Start-Sleep -Seconds 5
}
# fallback: register explicitly if no client key exists yet
$keys = "C:\Program Files (x86)\ossec-agent\client.keys"
if ((Test-Path $keys) -and ((Get-Item $keys).Length -eq 0)) {
    & "C:\Program Files (x86)\ossec-agent\agent-auth.exe" -m 192.168.122.1 | Out-Host
}
Get-Service -Name WazuhSvc -ErrorAction SilentlyContinue | Start-Service -ErrorAction SilentlyContinue

# extra event channels: OpenSSH logins + PowerShell script-block (4104) + optional Sysmon
if (Test-Path $ossecConf) {
    $conf = Get-Content $ossecConf -Raw
    $add = ""
    if ($conf -notmatch 'OpenSSH/Operational') {
        $add += "<localfile><location>OpenSSH/Operational</location><log_format>eventchannel</log_format></localfile>`r`n"
    }
    if ($conf -notmatch 'PowerShell/Operational') {
        $add += "<localfile><location>PowerShell/Operational</location><log_format>eventchannel</log_format></localfile>`r`n"
    }
    if ($add -ne "") {
        Set-Content -Path $ossecConf -Value ($conf -replace '</ossec_config>', ($add + '</ossec_config>'))
        Restart-Service -Name WazuhSvc -ErrorAction SilentlyContinue
        Write-Host "ossec.conf extended with extra event channels"
    }
}

# --- 6. bait file for the UAC-bypass proof (admin-read only) ------------------
New-Item -ItemType Directory -Force -Path C:\vsct\protected | Out-Null
Set-Content -Path C:\vsct\protected\secret.txt -Value "VSCT-LAB-SECRET-CONFIDENTIAL"
icacls C:\vsct\protected\secret.txt /inheritance:r /grant "Administrators:F" /grant "SYSTEM:F" | Out-Null

# --- 7. labadmin autologon ----------------------------------------------------
# The T1548.002 flow needs a medium-token *interactive* session; after reboots
# the labadmin console session is provided by autologon (lab-only plaintext —
# the same password already ships in the unattend).
$wl = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
Set-ItemProperty -Path $wl -Name AutoAdminLogon    -Value "1"
Set-ItemProperty -Path $wl -Name DefaultUserName   -Value "labadmin"
Set-ItemProperty -Path $wl -Name DefaultDomainName -Value $env:COMPUTERNAME
Set-ItemProperty -Path $wl -Name DefaultPassword   -Value "LabAdmin#2026"

New-Item -ItemType File -Force -Path C:\vsct\setup.done | Out-Null
Write-Host "== VSCT win-ep-1 setup done"
Stop-Transcript
