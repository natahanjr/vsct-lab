# VSCT Lab — pre-reboot preflight on win-ep-1:
#  1) make sshd auto-start (capability install may reset it)
#  2) install a SYSTEM start-time keepalive task (sshd + WazuhSvc)
#  3) install the host pubkey for labadmin (admin users: administrators_authorized_keys)
$ErrorActionPreference = 'Continue'

'== 1) sshd auto-start:'
Set-Service -Name sshd -StartupType Automatic
"   sshd StartType now: " + (Get-Service sshd).StartType

'== 2) keepalive task:'
$tr = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\vsct-sshd-keepalive.ps1'
schtasks /create /tn vsct-sshd-keepalive /tr $tr /sc onstart /ru SYSTEM /f
schtasks /query /tn vsct-sshd-keepalive /fo LIST | Select-String 'TaskName|Status|Run As'

'== 3) host key for labadmin:'
$src = 'C:\Users\labadmin\vsct-host-key.pub'
$dst = 'C:\ProgramData\ssh\administrators_authorized_keys'
if (Test-Path $src) {
    $key = (Get-Content $src -Raw).Trim()
    if (-not $key) { '   ERROR: uploaded pubkey is empty' }
    else {
        if (-not (Test-Path $dst)) { New-Item -Path $dst -ItemType File -Force | Out-Null }
        $existing = @(Get-Content $dst -ErrorAction SilentlyContinue)
        if ($existing -contains $key) {
            '   key already present'
        } else {
            Add-Content -Path $dst -Value $key -Encoding ascii
            '   key appended'
        }
        # required ACLs: Administrators + SYSTEM only
        icacls $dst /inheritance:r /grant 'Administrators:F' /grant 'SYSTEM:F' | Out-Null
        '   acl:'
        icacls $dst
    }
} else {
    '   ERROR: vsct-host-key.pub not uploaded'
}

'== 4) labadmin autologon (lab-only plaintext):'
$wl = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
Set-ItemProperty -Path $wl -Name AutoAdminLogon    -Value '1'
Set-ItemProperty -Path $wl -Name DefaultUserName   -Value 'labadmin'
Set-ItemProperty -Path $wl -Name DefaultDomainName -Value $env:COMPUTERNAME
Set-ItemProperty -Path $wl -Name DefaultPassword   -Value 'LabAdmin#2026'
$wlv = Get-ItemProperty -Path $wl
"   AutoAdminLogon=" + $wlv.AutoAdminLogon + "  user=" + $wlv.DefaultUserName + "  domain=" + $wlv.DefaultDomainName

'== done preflight'
