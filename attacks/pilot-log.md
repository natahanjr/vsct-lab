# M3 pilot executions — verification log

Every execution is found in the Wazuh archive via `agent.name` + UTC window queries
against `wazuh-archives-*` (host-side helper: `query-archive.py --agent <n> --from <T0>
--to <T1> --marker <m> [--mode any|full_log]`). Bulk audit events can take ~1–2 min to
fully index, so verification queries retry for a few minutes before concluding.

> **Windows endpoints (win-ep-1):** the archive is the Windows event channel data
> (`Security` 4688 process creation with `mandatoryLabel` + `tokenElevationType`,
> OpenSSH operational log, Schtasks operational log). Integrity assertions use
> `mandatoryLabel` (`S-1-16-8192` = medium, `S-1-16-12288` = high) and
> `tokenElevationType` (`%%1938` = limited/deny-only, `%%1936` = full).
> See the "Windows pilot (T1548.002)" section below.

| # | exec_id | Technique | Host | Window (UTC) | rc | Verification evidence | capture_verified |
|---|---------|-----------|------|--------------|----|-----------------------|------------------|
| 1 | `20261017T154340-t1548003-ep2-r1` | T1548.003 | ubuntu-ep-2 | 15:43:40–15:43:41 | 0 | 73 docs with `key=vsct_exec` (execve set), USER_AUTH / LOGIN `auid=1001`, sudo journald lines; stdout shows sudo -l listing → `uid=0(root)` + payroll header | ✅ |
| 2 | `20261017T154549-t1068-ep2-r1` | T1068 | ubuntu-ep-2 | 15:45:49–15:45:50 | 0 | 36 docs with `key=vsct_exec`; journald shows `EXECVE a0="/usr/local/bin/backup-helper"` and `PATH ... mode=0104755` (SUID setuid bit visible); stdout `uid=1001` → `uid=0(root)` + payroll header → `uid=1001` | ✅ |
| 3 | `20261017T154606-t1078-ep2-r1` | T1078 | ubuntu-ep-2 | 15:46:06–15:46:07 | 0 | 10 docs matching `acct="svc-backup"` (sshd accepted-password + PAM USER_* records); discovery command output captured | ✅ |
| 4 | `20261017T162536-t1548003-ep2-r2` | T1548.003 | ubuntu-ep-2 | 16:25:36–16:25:37 | 0 | 4 watch docs `key=vsct_finance` (two payroll reads by the `find -exec` root sh; each mirrored audit.log+journald); sudo session lines; stdout `uid=0(root)` + payroll header | ✅ |
| 5 | `20261017T162719-t1068-ep2-r2` | T1068 | ubuntu-ep-2 | 16:27:19–16:27:20 | 0 | 6 watch docs (2 each): `vsct_conf` write, `vsct_finance` read, `vsct_suid` SUID exec; stdout `uid=1001` → `uid=0(root)` + payroll header | ✅ |
| 6 | `20261017T162902-t1078-ep2-r2` | T1078 | ubuntu-ep-2 | 16:29:02–16:29:03 | 0 | 33 docs matching `svc-backup` (PAM USER_AUTH/USER_ACCT/CRED_ACQ/LOGIN/USER_START + sshd Accepted password, both locations); the session's `ls -la` also triggered 4 `vsct_finance` watch docs (coreutils ACL check: `getxattr`/`listxattr` → ENODATA) | ✅ |
| 7 | `20261017T225418-t1078-ep1-r1` | T1078 | ubuntu-ep-1 | 22:54:18–22:54:19 | 0 | **900-s geometry validation** (post-M3 pre-approval smoke, full `collect.py` path): 14 docs matching `svc-backup` (PAM USER_AUTH/USER_ACCT/CRED_ACQ + sshd auth chain, `@timestamp` 22:54:20.011+). Session QC **22.31 eps — in-stratum** (2–50); loadgen 8978 events/900 s (syslog 6291 · web 1809 · sudo 878), fail=0, clean exit | ✅ |

Rows 4–6 (r2 series) ran under the **final targeted-watch policy** (below);
rows 1–3 ran under the abandoned blanket-execve policy. Row 7 is a post-M3
pre-approval smoke (excluded from the confirmatory corpus).
All seven label lines are set to `capture_verified: true`
(`python3 mark-verified.py <exec_id>` on the runner).

## Notes for future verification queries

- **`query_string` default fields do not cover `full_log`.** For raw-text markers
  (e.g. `backup-helper`, `payroll.csv`) use `match_phrase` / `match` on `full_log`.
  Markers that live in decoded fields (`key`, `acct`) work with `query_string`.
- **Pad verification windows by a few seconds.** The orchestrator's `T0..T1` is the
  playbook wall-clock span (often 1–2 s); audit records carry an `@timestamp`
  ~1–2 s after the action (T1548.003 r2: `T1=16:25:37`, docs stamped
  16:25:38–16:25:39). Use `T0−10 s .. T1+30 s` when verifying, and the same
  padding around regime windows in the M4 measurement runs.
- Both telemetry paths carry the events: `/var/log/audit/audit.log` (agent localfile)
  and the journald mirror (`audit: ...` lines) — ~2 docs per watched syscall.
- File watches are broad: besides reads/writes, `-p a` also captured the
  `ls`-induced xattr syscalls (row 6) — expect occasional non-`head`/`cat` watch hits.
- A failed `sshpass` connect (wrong sshd config) writes a log file but **no label**
  (orchestrator only records rc=0 executions; `--record-failed` forces otherwise).

## Telemetry-policy change (2026-10-17, later)

Pilots 1–3 were verified while the endpoints ran **blanket execve audit
rules** (`key=vsct_exec`). Measurement showed that policy inflated benign archive
volume ~14× at the low regime (1.30 → 18.3 eps; see `benign/README.md`,
telemetry-policy experiment), so both endpoints were re-provisioned with
**targeted watches**:

- `vsct_suid` — exec of `/usr/local/bin/backup-helper`
- `vsct_finance` — access to `/srv/finance/payroll.csv` (`rwa`)
- `vsct_conf` — write/attr change on `/tmp/backup.conf`

Every watched access yields ~2 docs (audit.log + journald mirror). The `vsct_exec`
records of pilots 1–3 remain valid (historical artifacts, not comparable across
the policy change).

## Windows pilot (T1548.002 — UAC bypass via fodhelper)

The Windows technique needed three iterations before the full chain executed and
was captured; the r1/r2 labels document failed pilots (kept for the record, not
verified), r3 is the verified execution.

| # | exec_id | Technique | Host | Window (UTC) | rc | Verification evidence | capture_verified |
|---|---------|-----------|------|--------------|----|-----------------------|------------------|
| W1 | `20261017T191248-t1548002-win1-r1` | T1548.002 | win-ep-1 | 19:12:48–19:13:34 | 0 | partial — medium agent + fodhelper 4688 captured, but the agent process was **killed by Windows Defender** (`Behavior:Win32/UACBypassExp.T!gen`, action "Remove" on the writing process) before the elevated payload ran; no payload proof | ❌ (pilot) |
| W2 | `20261017T193622-t1548002-win1-r2` | T1548.002 | win-ep-1 | 19:36:22–19:37:01 | 0 | partial — agent survived (Defender path exclusions), but fodhelper was created **medium** (`%%1938`): the SSH/secondary-logon context has a non-interactive window station, so the UAC elevation broker cannot operate; no hijack fired | ❌ (pilot) |
| W3 | `20261017T200254-t1548002-win1-r3` | T1548.002 | win-ep-1 | 20:02:54–20:03:34 | 0 | **full chain**: `schtasks.exe /create` + `/run` (20:03:04–05, T1053.005) → `powershell.exe` **MEDIUM** `%%1938` parent `svchost.exe` by `WIN-EP-1$` (20:03:05.707, medium agent in the interactive session) → `fodhelper.exe` medium (20:03:14.434) → `fodhelper.exe` **HIGH** `%%1937` by `WIN-EP-1$` (20:03:15.454, AppInfo auto-elevation) → `cmd.exe` **HIGH** child of fodhelper running `vsct-payload.cmd` (20:03:15.464) + `whoami /groups` HIGH (20:03:15.473); agent proof: medium secret read **DENIED**; payload proof: High + `VSCT-LAB-SECRET-CONFIDENTIAL` | ✅ |
| W4 | `20261017T222028-t1548002-win1-r1` | T1548.002 | win-ep-1 | 22:20:28–22:21:02 | 0 | **full chain on the v2 collection path** (first end-to-end smoke: loadgen v2 + WMI-detached spawn + `collect.py`): `schtasks /delete`·`/create`·`/run` (22:20:33–36.9) → medium agent `powershell.exe` `%%1938` (22:20:36.906, Task Scheduler) → `fodhelper.exe` medium `%%1938` (22:20:45.395) + `consent.exe` → `fodhelper.exe` **HIGH** `%%1937` (22:20:45.403) → **HIGH** `cmd.exe` running `vsct-payload.cmd` (22:20:46.838) + `whoami /groups` HIGH (46.843) → `dllhost.exe` UAC host (48.362); cleanup `/delete` (20:59.469). Loadgen emitted 152/300 s, fail=0, clean exit. QC note: 300-s window measured **2.38 eps (flagged out-of-stratum)** — the exec window itself carries ~360 events (attacker SSH-session churn); 900-s geometry fixed this (see W5) | ✅ |
| W5 | `20261017T223352-t1548002-win1-r2` | T1548.002 | win-ep-1 | 22:33:52–22:34:26 | 0 | **900-s geometry validation** (same v2 path, `collect.py` duration=900): chain confirmed — `vsct-uac-agent` ×8 (22:33:57.145+), medium agent `vsct-agent.ps1` ×5 (22:33:57.450+), `fodhelper.exe` ×3 (22:34:07.336), HIGH payload `vsct-payload.cmd` (22:34:07.375). Session QC **1.71 eps — in-stratum** (<2); loadgen 451 emissions/900 s, fail=0, clean exit | ✅ |

### Root causes found along the way (W1/W2)

1. **Windows Defender censors the attack.** The behavior engine detects the
   ms-settings hijack write (`Behavior:Win32/UACBypassExp.T!gen`) and kills the
   writing process; later it also detects the elevated payload's command line
   (`VirTool:Win32/UACBypassExp.gen!B`) and removes the process. Process/path
   exclusions do **not** suppress behavior detections.
2. **Auto-elevation needs an interactive window station.** SSH-launched
   (even secondary-logon) processes run on a non-interactive station; the UAC
   broker cannot silently elevate there, so `fodhelper.exe` ends up created with
   a medium token (`%%1938`) and the hijack never fires.

### Fixes applied (became the final technique pattern)

- **Lab control:** Tamper Protection toggled off in the Windows Security UI on
  the console, then `DisableRealtimeMonitoring` / `DisableBehaviorMonitoring` /
  `DisableScriptScanning` / `DisableIOAVProtection` / `DisableBlockAtFirstSeen`
  disabled via `Set-MpPreference` (see `vms/win-defender-disable.ps1`). Endpoint‑AV
  auto-remediation is out of scope for the Wazuh-detection study; the Wazuh
  agent's own telemetry pipeline is unaffected.
- **Interactive positioning:** autologon switched to `labadmin`, giving the
  endpoint a logged-on *medium-integrity interactive* session (the context where
  UAC bypasses live). The playbook creates a scheduled task **as labadmin for
  itself** (no stored password → interactive token → medium, `WinSta0`) and runs
  the agent inside it — this also adds a real T1053.005 observable
  (`schtasks.exe` 4688, Schtasks operational-log events).
- **Vehicle survey (embedded-manifest audit, `vms/win-manifest.ps1`):**
  still `autoElevate=true`: `fodhelper`, `computerdefaults`, `slui`, `msra`,
  `wsreset`, `changepk`, `dccw`, `taskmgr`; no longer: `sdclt`,
  `infdefaultinstall`, `runonce`, `DevicePairingWizard`. Empirically fired the
  hijack in the medium interactive context: `fodhelper` ✅, `computerdefaults` ✅;
  `wsreset` + AppX-handler: ❌ (dead on this build). Playbook uses `fodhelper`
  (original design).
- UAC elevation artifacts (`consent.exe`, the `dllhost` UAC consent COM host)
  appear in the 4688 stream around the elevation — useful additional observables.

### Notes for future Windows verification queries

- The task-created agent chain: parent of the medium `powershell.exe` is
  `svchost.exe` (Task Scheduler), creator `WIN-EP-1$`.
- The elevated respawn of `fodhelper.exe` has creator `WIN-EP-1$` (AppInfo) and
  `%%1937` (default-type full token) while the medium instance shows the agent as
  parent and `%%1938`.
- The hijacked payload's `cmd.exe` is a **child of the HIGH `fodhelper.exe`** —
  the strongest single indicator of a completed auto-elevation hijack.
- `schtasks /create` prints a benign "Task may not run because /ST is earlier
  than current time" warning when `/st 00:00` is in the past — expected.
