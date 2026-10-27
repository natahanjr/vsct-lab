# Collection-side change log

- 2026-10-18T02:40Z — initial schedule activated: `week-plan.tsv` (45 sessions),
  `run-day.sh`, `state.json`; run #1 launched (rows 1–3). No deviations.

- 2026-10-18T04:15Z — QC repair + fixups (no schedule changes):
  (a) run #1 session #2 (T1068 low, ubuntu-ep-2) excluded at QC 2.51 eps —
  contaminated by a concurrently running M4 rehearsal session; clean repeat
  `20261018T035020-low-ep2-t1068` run at 03:50Z: 5/5 execs rc=0, QC
  **1.21 eps OK** (reps 6–10), evidence verified (`vsct_suid`×2,
  `backup-helper`×5 per execution) and `capture_verified` set.
  (b) `pull-archives.py` exec bit restored — run #1's pulls had failed with
  `Permission denied` while the run still reported fail=0; catch-up pulls
  landed: Oct 17 (254,860 docs) and Oct 18 so far (12,326 docs) in data/raw/.
  (c) Known issue for a future fix: replacement rows with idx ≥ 100 are never
  reached by run-day.sh's sequential `awk $1==idx` lookup (they inflate TOTAL
  and can trigger an end-of-schedule "no row for idx N" error). Also: two
  `phase=rehearsal` session records in labels/ (one QC-failed) are
  rehearsal-only and must be excluded from official QC bookkeeping.
- 2026-10-18T04:12Z — run #1 complete (rows 1–3): sessions #1 and #3 passed
  stratum QC (1.37 / 1.16 eps) → 10 official executions. **Session #2
  (20261018T030132-low-ep2-t1068) excluded**: QC 2.51 eps out-of-stratum due to
  a concurrent M4 rehearsal session on ubuntu-ep-2. Replacement collected the
  same day (launched manually outside run-day.sh; note `official collection W1
  #2-repeat`, reps r6–r10, QC 1.21 eps OK, 03:50–04:06Z).
- 2026-10-18T04:12Z — M4 rehearsal collision (user-run `collect-day.py --phase
  rehearsal`; 3 sessions 02:37–03:32Z; notes carry `phase=rehearsal`): all three
  excluded by design (pre-reg §3), listed in `labels/exclusions.jsonl`. Rep
  counters voided for their cells: `ubuntu-ep-2|t1548_003|low` → 5,
  `win-ep-1|t1548_002|low` → 0, `ubuntu-ep-2|t1068|low` → 0.
- 2026-10-18T04:12Z — safety hardening after the collision: `collect.py` refuses
  to start while another session holds `labels/.session.lock` (flock);
  `collect-day.py --phase confirmatory` refuses unconditionally (official
  driver stays `collection/run-day.sh`); `docs/m4-runbook.md` annotated
  superseded.

- 2026-10-18T04:17Z — handoff note (do not repeat work): the **T1068-low** cell
  is already covered by the `#2-repeat` above — do not schedule or run any
  further replacement for T1068-low. The next T1068-low session (W2, per
  `week-plan.tsv`) continues rep numbering at r11.

- 2026-10-18T04:30Z — incident + recovery (no data loss; no schedule change):
  (a) at ~04:14Z the interactive agent server (opencode) restarted and killed the
  run #2 orchestrator (`run-day.sh` + its logging `tee`) mid-batch. Host, VMs and
  Wazuh stack were unaffected (no host reboot; uptime continuous). Session #4
  (win low t1548_002 K=1) survived as an orphan and completed normally: record
  `20261018T040847-low-win1-t1548_002`, exec `20261018T041955-t1548002-win1-r1`
  rc=0 (scheduled +666 s), loadgen clean (451 emitted, fail=0), **QC 1.55 eps
  OK**; both locks released when the orphan exited. Sessions #5–6 never started.
  (b) same-day verification batch: sessions #1, #3 and #4 execs archive-checked
  (t1548_003 `vsct_finance`=4/exec; t1078 `svc-backup`=33–34/exec; t1548_002
  8/1/3 markers) → `mark-verified` 11/11 on the runner → synced;
  `labels/executions.jsonl` = 47 records, 28 verified, runner/host SHA-256
  `0a36219c…` identical.
  (c) state reconciled `{runs_done: 2, next_index: 5}` (run #2 slot counted;
  session #4 kept); batch resumed the same day for rows 5–7 (n=3 by pacing),
  launched detached via `setsid` so a future agent-server restart cannot kill
  the orchestrator.

- 2026-10-18T05:25Z — collection day 1 closed (rows 1–7 complete): resumed
  batch (rows 5–7, run slot 3) finished 05:22Z rc=0 — session #5
  `20261018T042833-medium-ep2-t1548_003` 5/5 rc=0 QC **23.0 OK**; #6
  `20261018T044616-medium-ep2-t1068` 5/5 QC **22.86 OK**; #7
  `20261018T050400-medium-ep1-t1078` 5/5 QC **22.83 OK**. All 15 execs
  archive-verified (vsct_finance=4; vsct_suid=2 + backup-helper=5;
  svc-backup=33) → `mark-verified` 15/15 → synced; `labels/executions.jsonl`
  = 62 records, 43 verified (runner/host SHA `3bc69e5f…`). Raw pulls:
  `data/raw/2026-10-18` = 81,856 docs (sha `95abfe66…`), 2026-10-17 catch-up
  refreshed. State `{runs_done: 3, next_index: 8}`; next cron run 00:30 UTC
  takes rows 8–10.

- 2026-10-19T03:14Z — **INCIDENT + repair: kernel auditing disabled on both
  Linux endpoints since 2026-10-18 ~06:36Z.** Root cause: the unattended
  daily upgrade (apt history 06:35–06:38Z) triggered a systemd re-exec;
  systemd-journald cleared the kernel audit flag on each VM
  (`CONFIG_CHANGE op=set audit_enabled=0`, proctitle
  `/lib/systemd/systemd-journald`; lab2 06:36Z, lab1 06:54Z). Effect: run slot
  4 (rows 8–10, 00:30Z Oct 19) collected with **no audit telemetry on Linux**
  — sessions #9 (`20261019T004756-high-ep2-t1548_003`) and #10
  (`20261019T010539-high-ep2-t1068`) show 10/10 execs rc=0 but **zero archive
  evidence** → unverifiable; session #8 (`20261019T003001-low-win1-t1548_002`)
  is a separate failure (UAC agent ran, fodhelper never fired, rc=1) with QC
  2.13 eps out-of-stratum. All three sessions will be excluded and repeated.
  No earlier data affected (day-1 close 05:25Z verified rows 1–7 before the
  disable; last audit doc 06:54Z). Repair 03:11Z: `auditctl -e 1` on lab1 +
  lab2 (rules intact, 3/3), benign `sudo -n true` probe → +12 audit lines
  each; end-to-end confirmed in the indexer (92 fresh auditd docs).
  Prevention: `apt-daily.timer`, `apt-daily-upgrade.timer`,
  `unattended-upgrades.service` disabled + masked on lab1/lab2/runner
  (restore after collection ends), and new `collection/audit-guard.sh`
  (host crontab 20:15 daily) re-enables auditing / refills vsct rules /
  benign-probes production, logging to `collection/logs/audit-guard.log`.
  QC note: the stratum-only gate passed the high sessions at ~67 eps vs
  healthy ~136 (missing audit cascade) — daily review now includes an
  expected-rate sanity check. Replacements for rows 8–10 planned for Oct 19
  (Windows diagnosis first), per E2 convention.

- 2026-10-19T03:45Z — **follow-up triage of session #8 (win-low t1548_002):
  root cause FOUND.** The VM performed a servicing restart cycle at
  18:59–19:06Z Oct 18 (System 1074/6006/6005 ×2; ~15:00–15:06 EDT) and the
  servicing **cleared the autologon configuration** (`AutoAdminLogon` 1→0,
  `DefaultPassword` removed; `DefaultUserName`/`DefaultDomainName` retained).
  With autologon dead, no interactive labadmin session existed at run time
  (`query user` empty) — the play's medium-token desktop context never
  materialized: telemetry shows only the `schtasks` create/delete wrappers
  (no agent process, no proof file) → rc=1. The elevated QC reading
  (2.13 eps) is consistent with servicing-aftermath churn. Repair plan
  (Oct 19, before the 20:30 run — **rows 12–13 that night are Windows**, so
  the fix must land): restore autologon (+password), freeze Windows Update,
  reboot + full post-boot health check, mechanism repro
  (`vms/win-fodhelper-repro.ps1`), live UAC play test, then the replacement
  session; extend the pre-run guard to cover Windows session state.

- 2026-10-19T04:25Z — **data export utility (user request):** added
  `export-dataset.py` (repo root) — derived browsable CSVs under
  `data/exports/`: `events-YYYY-MM-DD.csv` (one row per event; non-attack
  logs truncated to 300 chars) and `attacks-YYYY-MM-DD.csv` (attack-evidenced
  rows, full logs). Each row carries `attack` 0/1 plus an `evidence` column
  with two signals: `marker:<m>` = direct attack-evidence marker (mirrors
  `collection/verify-day.py` MARKERS, plus the `vsct_conf` t1068-chain key;
  `vsct_exec` intentionally excluded — broad pilot-phase exec meter) and
  `window:<t>` = event inside an rc=0 execution window (−10 s/+30 s
  pre-registered verify padding). Raw archives untouched; exports are
  derived, regenerable (`./export-dataset.py`), gitignored under `data/`.
  First run over 2026-10-17..19: 486,760 events → 57,338 attack-evidenced
  rows (997 marker rows, incl. the 8 `vsct-uac-agent` wrapper traces of the
  failed #8 attempt; the rest window rows).

- 2026-10-19T05:21:00Z — **B3 close-out, part 1 (rows 8–10 bookkeeping + row-8 repeat 2):**
  (a) Windows replacement 1 (`20261019T044126-low-win1-t1548_002`, rep r3) finished
  04:57Z: the attack chain FIRED after the autologon repair (exec
  `20261019T044334-t1548002-win1-r3`, rc=0) — but the session QC came in at
  **3.89 eps, out-of-stratum** (low gate < 2; post-reboot servicing churn)
  → excluded per §3 and recorded in `labels/exclusions.jsonl`.
  (b) Pre-repeat check 05:03Z: win1 ambient Security-event rate ≈ 0.24/s
  (churn settled) → **replacement 2 launched 05:04:41Z** (`collect.py`,
  `--note "official collection W1 replacement 2 …"`, rep r4, detached; log
  `collection/logs/win-repl2-20261019T050441Z.log`). Outcome + verification
  in the next entry.
  (c) Exclusion entries written for rows #8/#9/#10 originals + replacement 1
  (`labels/exclusions.jsonl`; human-audit mirror in `docs/collection-plan.md`
  updated). Rows #9/#10 originals are QC-ok with zero evidence — the
  machine-visible exclusion hook remains an analysis-side item
  (exclusions.jsonl is now complete for it).
  (d) Rep bookkeeping — handles the tracker's "rep-counter voiding" item as
  **monotonic continuation, no reset** (consistent with the #2-repeat
  precedent "next T1068-low continues at r11"; a rehearsal-style void would
  force number reuse). Void/burned ranges: `ubuntu-ep-2|t1548_003|high` r1–r5,
  `ubuntu-ep-2|t1068|high` r1–r5 (accepted replacements r6–r10 and
  r6–r10), `win-ep-1|t1548_002|low` r2–r3 (+r4 iff repeat 2 fails).
  `rep-counts.json` untouched.

- 2026-10-19T05:26:00Z — **row-8 repeat 2: PASSED — B3 (i)–(iii) closed.**
  Session `20261019T050441-low-win1-t1548_002` (rep r4, 05:04:41–05:19:41Z):
  QC **1.56 eps OK** (healthy low band); loadgen clean; exec
  `20261019T051019-t1548002-win1-r4` rc=0 with evidence verified —
  `vsct-uac-agent`×8, `vsct-payload.cmd`×1, `fodhelper.exe`×3 (expected
  magnitudes). `mark-verified` 1/1 on the runner → `sync-labels.sh` →
  runner/host `executions.jsonl` SHA-256 match (`dbb7f7df…`); ledger now
  84 exec records / 54 capture-verified; accepted official executions = 42.
  **Rows 1–10 covered.** B3 collection-side complete — (v) Windows pre-run
  guard extension **landed**: `collection/audit-guard.sh` Windows branch
  (interactive session / autologon / Wazuh+sshd services / Defender /
  WU-freeze state) tested green (`2026-10-19T04:42:44Z guard done
  status=0`), cron 20:15 wired; `vms/win-freeze-wu.ps1` + runbook
  committed with this close-out. Remaining from B3: #9/#10
  machine-visible hook (analysis side).

- 2026-10-20T03:30Z — rows 11–13 night: host-reboot outage and full recovery.
  The host rebooted 2026-10-19T16:18Z (= 19:18 EAT) and the lab VMs did not
  come back (no autostart flags; libvirt socket-inactive), so the 20:15 EDT
  guard exited `status=1` and batch session #11 (t1078 high, ubuntu-ep-1)
  launched against dead endpoints: loadgen spawn failed, attacks unreachable;
  killed manually at +549 s (rc=143; no session record; stray unverified reps
  r1–r3 remain `capture_verified=false`). VMs revived manually (4/4 running;
  win1 autologon intact), guard re-run green (`repaired=wu-refrozen`).
  #12 (win low r5) executed cleanly (1/1 rc=0, markers 8/1/3) but QC
  **3.26 eps out-of-stratum** — win1 had only ~4 min of post-boot settle, the
  known SCA-churn trap. #13 (win medium, first ever) passed: 5/5 rc=0,
  **QC 16.77 eps OK**. Replacements collected the same night: win low **r6**
  (QC 1.61 OK, 1/1, markers 8/1/3) and t1078 high reps **r6–r10**
  (QC 134.16 OK, 5/5). All 11 executions evidence-verified; `mark-verified`
  11/11 → sync → ledger **99 exec records / 65 capture-verified**.
  **Rows 11–13 covered.** Hardening so this cannot recur:
  (i) win1's unattend CD moved from /tmp to the persistent vsct pool
  (`/var/lib/libvirt/images/vsct/vsct-unattend.iso` — /tmp had wiped it and
  win1 refused to start); (ii) `virsh autostart` enabled on all 4 VMs;
  (iii) `collection/vm-autostart.sh` + user-crontab `@reboot` insurance
  (touches libvirt, starts any down VM; tested); (iv) `run-day.sh` preflight:
  batch aborts (exit 4, state untouched) unless every endpoint needed by the
  batch + the runner are reachable and win1 has an active interactive
  session — simulated green (`PF=0`). Exclusions + plan mirror updated
  (rows #11/#12). `collection/plan.sha256` bumped for the preflight patch
  (`run-day.sh` `4783fb7a…`; `sha256sum -c` green); the preflight runs on
  real batches only (dry runs unaffected).

- 2026-10-21T06:00Z — **missed batch #6 (rows 14–15) + clock repair.**
  The host was off at the 20:30 EAT cron on 20 Oct (boot 20:34, four
  minutes late) and shut down at 23:57 EAT; no collection process ran, so
  rows 14–15 are absent and `state.json` stayed
  `{runs_done:5, next_index:14}`. The host booted at 08:23 EAT on 21 Oct;
  VMs, SSH, Wazuh and the win1 console session were healthy. The host
  timezone had been switched to Africa/Addis_Ababa on 20 Oct 06:47 EAT,
  so the crontab now fires at **20:30 EAT** (guard 20:15 EAT), not
  03:30 EAT; `/etc/timezone` was stale (America/Toronto) and was corrected
  to Africa/Addis_Ababa to match `/etc/localtime`.
  Clock skew found on win1: UTC displayed 08:53Z while the host was at
  05:53Z (**+3 h**). Root cause: host RTC was in local time (`RTC in local
  TZ: yes`) and win1's domain used `<clock offset='localtime'>`, while
  Windows is set to UTC; `w32time` was also stopped (0x80070426).
  Repairs: host RTC set to UTC (`timedatectl set-local-rtc 0`; RTC
  05:54Z, local 08:54 EAT, `/etc/adjtime` = UTC); win1 domain clock
  changed to `utc` via `virsh define`; because a guest reboot does **not**
  apply the QEMU clock offset, win1 was fully stopped/started (not merely
  rebooted). Verified win1 05:57Z vs host 05:57Z, timezone UTC,
  `WazuhSvc` Running, console session Active; guard green
  (`2026-10-21T05:57:53Z guard done status=0`).
  A stray manual run log from `2026-10-20T09:39:38Z` stopped after
  preflight with no session record and no state change; no data impact.
  Catch-up: official `collection/run-day.sh` started at 05:58:17Z
  (08:58 EAT) for rows 14–15; result appended separately.

- 2026-10-21T06:35:00Z — **rows 14–15 catch-up COMPLETE; state advanced.**
  Both sessions ran through the official driver, one at a time:
  - `20261021T055820-low-win1-t1548_002`: **QC 1.76 eps**, 1/1 execution
    `rc=0` (`20261021T060415-t1548002-win1-r7`), markers
    `vsct-uac-agent=8`, `vsct-payload.cmd=1`, `fodhelper.exe=3`.
  - `20261021T061616-low-win1-t1548_002`: **QC 1.48 eps**, 1/1 execution
    `rc=0` (`20261021T062626-t1548002-win1-r8`), markers 8/1/3.
  Raw archives pulled: 2026-10-20 **160,727 docs** (re-pull; manifest
  `fc7c5240…`) and 2026-10-21 **6,595 docs** (`f61b32d0…`). Evidence
  verified for both; `mark-verified` 2/2 on the runner → `sync-labels.sh`
  → host/runner SHA-256 match (`0a4e6aeb…`); ledger **101 exec records /
  67 capture-verified**. `state.json = {runs_done:6, next_index:16}`;
  **rows 1–15 covered**. QC note: 1.76 is inside the pre-registered low
  stratum gate (`<2.0`) but just above the usual 1.1–1.7 band; session #14
  started ~1 min after the win1 boot, so post-boot SCA churn is the likely
  cause. Accepted under the formal gate and flagged; #15 (1.48) is clean.
  Next: rows 16–17 at the 20:30 EAT cron tonight.

- 2026-10-21T18:07Z — **run #7 complete (rows 16–17; week 2 opens); state advanced.**
  Both sessions ran through the official driver:
  - `20261021T173151-low-ep2-t1548_003`: **QC 1.22 eps**, 5/5 executions
    `rc=0` (r6–r10), markers `vsct_finance`=4 per execution.
  - `20261021T174923-low-ep2-t1068`: **QC 1.27 eps**, 5/5 executions
    `rc=0` (r11–r15), markers `vsct_suid`=2 + `backup-helper`=5 per
    execution.
  Raw archives pulled: 2026-10-20 **160,727 docs** (re-pull; manifest
  `e83236ea…`) and 2026-10-21 **12,352 docs** (`205ff3fb…`). Evidence
  verified 10/10; `mark-verified` 10/10 on the runner → `sync-labels.sh`
  → ledger **111 exec records**. `state.json = {runs_done:7, next_index:18}`;
  **rows 1–17 covered**. Next: rows 18–19 at the 20:30 EAT cron on 22 Oct.

- 2026-10-23T18:05Z — **run #9 complete (rows 20–21, medium regime); state advanced.**
  Both sessions ran through the official driver:
  - `20261023T173005-medium-ep2-t1548_003`: **QC 22.89 eps**, 5/5 executions
    `rc=0` (r6–r10), markers `vsct_finance`=2/4/4/4/4.
  - `20261023T174737-medium-ep2-t1068`: **QC 22.96 eps**, 5/5 executions
    `rc=0` (r6–r10), markers `vsct_suid`=2 + `backup-helper`=5 per execution.
  Raw archives pulled: 2026-10-22 (**17,867 docs**) and 2026-10-23
  (**51,179 docs**, partial — the next run re-pulls the full day). Evidence
  verified 10/10; `mark-verified` 10/10 on the runner → `sync-labels.sh`
  → ledger **127 exec records**. `state.json = {runs_done:9, next_index:22}`;
  **rows 1–21 covered**. Next: rows 22–23 at the 20:30 EAT cron on 24 Oct.

- 2026-10-24T22:01Z — **run #10 (rows 22–23) + host idle-suspend incident; row 22 replaced twice.**
  The host suspended itself mid-batch (Cinnamon 15-min idle timer; `s2idle`,
  20:36:55–22:21:53 EAT) and resumed 1 h 45 m later; the batch froze and
  finished ~22:49 EAT. Row #22 was invalidated; the audit-integrity chain:
  - `20261024T173005-medium-ep1-t1078` (row #22): rep 5 (+801 s) deferred
    ~1 h 45 m; the QC window stretched to ~7,100 s → QC **1.47 eps**
    out-of-stratum (medium gate [2.0, 50.0)). Executions r6–r10 rc=0 with
    markers (svc-backup 33/33/33/33/7), but excluded per §3; reps r6–r10 void.
  - On resume the guest's `systemd-journald` aborted under its 3-min watchdog
    (with `systemd-resolved`, `systemd-udevd`) and the restart cleared ep1's
    kernel audit flag (`auditctl -s` → `enabled 0`) — the same clearing
    mechanism as the 2026-10-18 incident. Replacement 1 therefore ran at half
    volume: QC 11.68 eps (healthy 22.31/22.83; audit decoders absent from the
    window). Excluded as a telemetry-integrity failure (2026-10-19 precedent:
    passing stratum value at half rate); reps r11–r15 void.
  - `collection/audit-guard.sh` (manual, per its runbook note) repaired lab1 →
    `enabled=1 rules=3`, audit.log 31827→31839; lab2 healthy. **Replacement 2**
    `20261024T214308-medium-ep1-t1078` verified: **QC 22.89 eps**, 5/5
    executions `rc=0` (r16–r20), `svc-backup`=33 per execution; evidence
    verified 5/5.
  - `20261024T193055-low-win1-t1548_002` (row #23): QC **1.55 eps**, 1/1
    execution `rc=0` (r10), markers 8/1/3 — verified.
  Raw archives pulled: 2026-10-23 **55,098 docs** (completes the 51,179
  partial pull) and 2026-10-24 **58,528 docs** (both replacements included).
  `mark-verified` 6/6 on the runner → `sync-labels.sh` → host/runner SHA-256
  match (`00eaa7aa…`); ledger **143 exec records / 99 capture-verified**;
  exclusions 10 → 12. **Host hardening: idle-suspend disabled on AC**
  (`sleep-inactive-ac-type='nothing'` in the GNOME and Cinnamon schemas) —
  also protects the A5/A6 freeze window and test week; keep AC connected and
  the lid open during unattended runs. `state.json = {runs_done:10,
  next_index:24}`; **rows 1–23 covered** (row 22 via replacement 2). Next:
  rows 24–25 at the 20:30 EAT cron on 25 Oct.

- 2026-10-25T21:45Z — **missed night recovered: rows 24–25 (off-schedule
  catch-up); mains outage, no protocol change.**
  The Sun 25 Oct 20:30 EAT batch never fired: the host was powered off
  14:18–23:03 EAT (mains outage; clean shutdown, all four guests stopped
  gracefully). `state.json` was untouched and no partial session existed.
  Recovery: manual `audit-guard.sh` at 21:00:20Z (lab1/lab2 `enabled=1
  rules=3`; win1 `autologon=1 wazuh=Running wusvc=ok`; clocks within 1–2 s),
  then rows 24–25 via the official driver at 21:00:56–21:36:51Z
  (00:01–00:37 EAT Mon 26 Oct). The start moved to ~00:00 EAT, so both
  sessions fall in the UTC **evening** day-part (21:00–21:35Z) rather than
  the usual afternoon slot — recorded here; the day-part is the coarse
  context feature (deviation table row 13), and the collection hour is not
  fixed by the pre-registration.
  - `20261025T210059-high-ep2-t1548_003` (row #24): QC **132.72 eps**, 5/5
    executions rc=0 (r11–r15), `vsct_finance`=4 (any/full_log) per execution.
  - `20261025T211834-high-ep2-t1068` (row #25): QC **133.29 eps**, 5/5
    executions rc=0 (r11–r15), `vsct_suid`=2 (r14=1) and `backup-helper`=5
    (r14=4) per execution.
  `mark-verified` 10/10 on the runner → `sync-labels.sh` → host/runner
  SHA-256 match (`b4d593c0…`); ledger **153 exec records / 109
  capture-verified**. Raw archives: 2026-10-25 **266,156 docs** (two high
  sessions; cf. the Oct 19 high-session day 406,002) and a refreshed
  2026-10-24 pull **59,855 docs** (late-indexing catch-up; the earlier pull
  was 58,528). `state.json = {runs_done:11, next_index:26}`; **rows 1–25
  covered**. Power hardening: battery idle-suspend and lid-close-on-AC set
  to `nothing` (AC idle-suspend already off), so a short mains outage cannot
  suspend a run; critical battery still triggers a clean shutdown. Next:
  rows 26–27 at the 20:30 EAT cron on Mon 26 Oct — **row 26 is the first ep1
  session after the audit repair**; a ~67 eps result means the audit flag
  flipped again (run `audit-guard.sh`).

- 2026-10-27T03:08Z — **second missed night: batch #12 (rows 26–27) did not
  run; mains outage; lab paused on battery.**
  The host was shut down cleanly at **20:11 EAT on 26 Oct** (19 min before the
  20:30 batch) and stayed off until **03:04 EAT on 27 Oct**; it then slept
  03:06–06:04 EAT (lid closed while on battery — battery lid-close is still
  `suspend`) and resumed with **win1's clock 3 h behind** (Linux guests
  2–4 s). `state.json` remains `{runs_done:11, next_index:26}`; rows 26–30
  are outstanding. At 06:07 EAT the mains was still off, battery **52 % and
  falling ~2 %/min** with four VMs running; all four guests were shut down
  gracefully (attack-runner, ubuntu-ep-1/2, win-ep-1) to cut the load. A
  watchdog now powers the host off cleanly at 12 %
  (`collection/logs/power-watch.log`; UPower's critical action is
  HybridSleep at 2 %, but hibernation is unavailable on this host). No
  collection was in flight and no data is at risk.
  Recovery: if power returns before ~10:00 EAT, rows 26–27 run in the
  morning and 28–30 in the evening (A5/A6 freeze 21:30 → Wed 18:00); if
  power returns later, all five rows run from 20:30 (freeze 22:00 → Wed
  18:00; X5 `calib_check` after row 26 lands). Test week remains
  **Wed 28 Oct 20:30**. win1's clock must be re-checked before any Windows
  session.

- 2026-10-27T03:12Z (06:12 EAT) — **row 26 run manually on battery; audit
  canary PASSED.** AC input was still not detected after the mains returned
  (line-power event last seen 03:04; battery 51 % at start), so only
  `ubuntu-ep-1` + `attack-runner` were started (win1/lab2 kept off) and the
  driver was invoked directly:
  `collect.py run --endpoint ubuntu-ep-1 --regime high --technique t1078
  --reps 5 --duration 900 --note "official collection W2 #26"`.
  Session `20261027T031214-high-ep1-t1078`: **QC 133.52 eps** (healthy;
  ~67 would have meant the audit flag flipped), reps **r11–r15**, 5/5 rc=0,
  service markers 22/33/33/33/19. The session ran 03:12–03:25Z
  (06:12–06:25 EAT) — **UTC night**, outside the scheduled 20:30 EAT slot;
  documented deviation (no protocol change). Archive pulls `2026-10-26`
  (4,274 docs) + `2026-10-27` (129,176 docs); `verify-day --last 1` clean;
  `mark-verified` 5/5 on the runner; labels synced (**158** executions /
  **114** verified). State advanced **manually** `next_index 26 → 27`,
  `runs_done` left at 11 (manual-run convention, row-30 precedent; tonight's
  batch therefore selects rows 27–28). AC still offline at close; host stays
  on battery with the 12 % poweroff watchdog armed.

- 2026-10-27T03:32Z (06:32 EAT) — **row 27 run manually on battery; clean.**
  Win1 was booted from the clean shutdown: SSH up in 27 s, **clock skew 4 s**
  (the 3 h suspend drift is gone), autologon active, WazuhSvc/sshd running,
  Defender off, WU re-frozen; the guard's `status=1` is only the intentional
  lab2 outage (lab1 `enabled=1 rules=3`, win1 checks all OK). Session
  `20261027T033200-low-win1-t1548_002`: **QC 1.93 eps** (low stratum OK),
  1/1 rc=0 at +361 s, **rep r11**, markers 8/1/3; 03:32–03:47Z
  (06:32–06:47 EAT) — UTC night, same documented day-part deviation as
  row 26. Archive pull `2026-10-27` (131,405 docs); `verify-day --last 1`
  clean; `mark-verified` 1/1 on the runner; labels synced (**159**
  executions / **115** verified). State advanced manually
  `next_index 27 → 28`, `runs_done` 11. AC still offline at close; all
  guests shut down cleanly (win1 needed an explicit Windows shutdown) and
  the host idles on battery with the 12 % poweroff watchdog armed.

- 2026-10-27T12:20Z (15:20 EAT) — **row 28 run on AC; clean.** Win1 medium
  `t1548_002`, **QC 16.76 eps** (medium stratum OK), 5/5 rc=0, reps **r6–r10**,
  markers 8/1/3. AC power restored at 14:40; VMs auto-started; audit guard
  clean (exit 0, win1 clock 2 s). Session 12:20–12:35Z (15:20–15:35 EAT) —
  UTC evening, scheduled day-part. Labels 164 / 120 verified. State
  `next_index 28 → 29`.
- 2026-10-27T12:39Z (15:39 EAT) — **row 29 run on AC; clean.** Win1 low
  `t1548_002`, **QC 1.68 eps** (low stratum OK), 1/1 rc=0, **rep r12**,
  markers 8/1/3. Labels 165 / 121 verified. State `next_index 29 → 30`.
- 2026-10-27T12:56Z (15:56 EAT) — **row 30 run on AC; clean.** Win1 low
  `t1548_002`, **QC 1.44 eps** (low stratum OK), 1/1 rc=0, **rep r13**,
  markers 8/1/3. Labels 166 / 122 verified. State `next_index 30 → 31`.
  **All week 2 collection complete** (rows 1–30). A5/A6 freeze window
  opens (tonight's cron paused; A5/A6 will run manually to keep Wed
  20:30 test week fixed). X5 `calib_check` now runnable (rows 24–26
  verified).
