# win-ep-1 operations runbook (post-boot checks & repairs)

Everything in this file was learned the hard way on 2026-10-17 (reboot #1).
Keep it next to the collection driver — the confirmatory phase depends on this
endpoint being up with a **labadmin interactive session** and Defender disabled.

## Quick post-boot health check (from the host)

```bash
ssh -o BatchMode=yes win1 'powershell -NoProfile -Command "
  query user
  Get-Service sshd,WazuhSvc | Format-Table Name,Status,StartType -AutoSize
  Get-ScheduledTask -TaskName vsct-sshd-keepalive | Select TaskName,State
  (Get-MpComputerStatus) | Select RealTimeProtectionEnabled,BehaviorMonitorEnabled,IsTamperProtected
  (Get-NetConnectionProfile) | Select Name,NetworkCategory
"'
```

Expected after a healthy boot:

| item | expected |
|---|---|
| `query user` | `labadmin` on `console`, STATE **Active** (autologon) |
| sshd service | **Running / Automatic** (recreated manually — see below) |
| WazuhSvc | Running / Automatic |
| keepalive task | Ready (runs at system start as SYSTEM) |
| Defender | RTP **False**, behavior **False**, tamper **False** |
| network profile | **Private** |

If all of the above matches, nothing else to do.

## Known failure modes and repairs

### 1. sshd service missing after a reboot

Cause: the `OpenSSH.Server` capability finalization during a reboot **deletes**
the pre-existing sshd service (it was in "marked for deletion" state) but its own
service registration did not run. Symptom: port 22 times out while the desktop
is fine.

Repair (elevated PowerShell **on the console** — or any admin shell once SSH is
back):

```powershell
New-Service -Name sshd -BinaryPathName C:\Windows\System32\OpenSSH\sshd.exe -StartupType Automatic
Start-Service sshd
netsh advfirewall firewall add rule name=vsct-sshd dir=in action=allow protocol=TCP localport=22
Set-NetConnectionProfile -InterfaceIndex 3 -NetworkCategory Private
```

To get an elevated shell on the console: `Win+R` → `powershell` → in the window
`Start-Process powershell -Verb RunAs` → click **Yes** on UAC (the elevation
broker works in the labadmin desktop session).

### 2. SSH host-key verification failures from the host

The OS sshd (System32, 9.5.6.2) generates its own host keys — the fingerprint
changes vs. the old GitHub-OpenSSH install. Fix once:

```bash
ssh-keygen -R 192.168.122.31
ssh -o StrictHostKeyChecking=accept-new win1 'echo ok'
```

(`UserKnownHostsFile=/dev/null` on the password-auth commands never populates
the real known_hosts — accept the key once with the real file.)

### 3. Defender protection re-enabled by the reboot

`Set-MpPreference` disables do **not** survive a reboot on this build. The
persistent mechanism is the Group Policy registry keys written by
`vms/win-defender-disable.ps1` (Tamper Protection is off, so they are honored):

`HKLM\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection`
→ `DisableRealtimeMonitoring`, `DisableBehaviorMonitoring`, `DisableIOAVProtection`,
`DisableScriptScanning`, `DisableBlockAtFirstSeen` = `1`.

The boot keepalive task (`vsct-sshd-keepalive` → `vsct-sshd-keepalive.ps1`)
re-runs the disable script at every boot as SYSTEM. If Defender ever shows
`RealTimeProtectionEnabled : True`, just re-run:

```bash
ssh -o BatchMode=yes win1 'powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\labadmin\win-defender-disable.ps1'
```

### 4. labadmin interactive session absent

The T1548.002 playbook needs the logged-on labadmin session (medium-token
interactive context). Autologon is configured:
`HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon` →
`AutoAdminLogon=1, DefaultUserName=labadmin, DefaultDomainName=WIN-EP-1`.
After a boot, verify with `query user` (see above); if the session is missing,
log on from the console (click the labadmin tile / enter the password) — or
check that autologon did not get reset by a servicing update.

**Update 2026-10-19:** labadmin autologon was cleared by an unattended
servicing cycle (this exact failure, session #8). WU is now frozen (see §5)
and the host guard (`collection/audit-guard.sh`, cron 20:15) re-arms autologon
and verifies the console session daily — self-healing.

### 5. Windows Update noise

First boots run Store-app updates + servicing (BITS/TrustedInstaller/TiWorker,
`WindowsUpdateClient` events 19/43/44). These add a few hundred benign docs per
burst to the archives. Do not calibrate or start sessions during a WU burst;
wait until the Services are back to Stopped (TrustedInstaller, BITS) and the
`eventID 44` bursts quiet down.

**Update 2026-10-19 — WU frozen:** `vms/win-freeze-wu.ps1` sets
wuauserv/bits/UsoSvc/WaaSMedicSvc + TrustedInstaller to **Disabled** and
`NoAutoUpdate=1` (persists across reboots; update tasks are ACL-protected but
neutered by the disabled services). Known quirk: **BITS reverts to Automatic
across a reboot** — the host guard re-freezes it each evening. Restore after
collection ends.

## Rebuild from scratch (checklist)

For a fresh VM (`vms/win-autounattend.xml` + `win-setup.ps1` via the unattend CD):

1. Install (`vms/06-create-windows-vm.sh`; clear the OOBE gates over the VNC
   console — region/keyboard/partition on 26H2). The Administrator first-logon
   runs `win-setup.ps1`: static IP .31, UTC, audit policy, OpenSSH, Wazuh agent,
   bait file, labadmin autologon, Private profile.
2. Host → upload the lab-control scripts:
   `scp vms/win-defender-disable.ps1 vms/vsct-sshd-keepalive.ps1 win1:C:/Users/labadmin/`
3. Tamper Protection OFF once, in the Windows Security UI (not scriptable).
4. Host → run `win-preflight.ps1` (sshd Automatic, keepalive task, host key in
   `administrators_authorized_keys`) and `win-defender-disable.ps1` (engines off
   + persistent policy keys).
5. Reboot once and run the post-boot health check above — a fresh capability
   finalization is exactly what deletes the sshd service (repair in §1).

## Reference facts

- labadmin console session is the **only** interactive session after a reboot
  (the Administrator console session died with the reboot — it is not needed).
- The scheduled T1548.002 agent task (`vsct-uac-agent`) is created/deleted per
  execution by the playbook; a stale task from a crashed run is pre-cleaned.
- Keepalive task definition: name `vsct-sshd-keepalive`, trigger `onstart`,
  run as `SYSTEM`, action `powershell.exe -NoProfile -ExecutionPolicy Bypass
  -File C:\Users\labadmin\vsct-sshd-keepalive.ps1`.
- Host SSH config alias `win1` → `labadmin@192.168.122.31`, key auth via
  `C:\ProgramData\ssh\administrators_authorized_keys` (host pubkey installed;
  ACLs: Administrators + SYSTEM only).

## Benign load generator (loadgen v2)

- Emitter: C# class compiled via Add-Type (`VsctEmitter`). Proc threads
  (`-ProcThreads`, default 2) spawn console children via
  `ProcessStartInfo{UseShellExecute=$false, CreateNoWindow=$true}`; a ps thread
  spawns `powershell -NoProfile` children, rate-capped at `-PsCap`
  (default 0.1/s — a PowerShell child costs ~3.6 s end-to-end on this VM).
- Each emission logs **~2 Security 4688 docs** (the child + a conhost.exe that
  this build spawns despite `CreateNoWindow`).
- Throughput: ~25 emissions/s achievable; the agent's eventchannel ingest
  saturates ~20-25 archived events/s. It **lags, never loses** events; keep
  requested rates <= 8 eps so 5-minute windows stay representative (higher
  requests are refused by `collect.py` — win+high is not a produced regime).
- Detached runs (used by `collect.py`): `win-loadgen-run.ps1` creates the child
  via `Win32_Process.Create` (WmiPrvSE parent). **Start-Process children are
  killed when the SSH session closes** (sshd job object) — do not go back.
- Status/kill helpers retry CIM queries (they can take 30-60 s under load) and
  report `UNKNOWN`/`KILL-UNKNOWN` instead of a false `DONE`/`none running`.
