# VSCT Lab — 3-Month Execution Plan

Start: **Mon 20 Oct 2026** · Practical work done: **~11 Jan 2027** (+1 week buffer to 18 Jan)

## What this lab must produce

1. ~3 weeks of controlled telemetry from 3 endpoints (2× Linux, 1× Windows) with:
   - benign volume in regimes: **quiet / low (<2 eps) / medium (2–50) / high (≥50)**
   - stealthy privilege-escalation executions, target ≥12 per technique per regime
2. Ground-truth labels for every malicious execution (schema in `docs/labels_schema.md`).
3. Head-to-head: **C1 baseline** (global-threshold RF) vs **C3+ VSCT** (volume-stratified, adaptive
   threshold) on a held-out final week. Primary metric: pooled low-volume ML-layer FNR reduction
   (target ≥50%, pre-registered guardrail "partial" otherwise).

## Architecture

```
host (Linux Mint, 23 GB RAM, 8 threads)
 ├── Wazuh single-node (docker)
 │     manager 1514/1515/55000 · indexer 9200 · dashboard 443
 ├── libvirt NAT network 192.168.122.0/24
 │    ├── ubuntu-ep-1     .11   2 GB   auditd + nginx/logger workload
 │    ├── ubuntu-ep-2     .12   2 GB   auditd + nginx/logger workload
 │    ├── attack-runner   .20   2 GB   orchestrator + attack playbooks
 │    └── win-ep-1        .31   4 GB   Win11 Ent eval + Wazuh agent (ISO downloading)
 └── data/ labels/ pipeline/  (this folder)
```

RAM budget: VMs ~10 GB + Wazuh ~5 GB + host ~4 GB ≈ 19/23 GB.
Keep the Windows VM stopped during Linux-only work if RAM gets tight.

## Weeks

| Week | Dates | Main thread | Parallel |
|------|-------|-------------|----------|
| W1 | Oct 20–26 | Prereqs; Wazuh up; default network; first base VM | document runbook |
| W2 | Oct 27–Nov 2 | Endpoints enrolled (2×Linux + Windows); telemetry verified | benign volume generator v0 |
| W3 | Nov 3–9 | Attack playbooks (4 techniques) + orchestrator + labels; pilot 10–20 execs | **pre-registration v1** |
| W4 | Nov 10–16 | **COLLECTION RUN 1** (3-week run starts, unattended dailies) | parser + canonical event schema |
| W5 | Nov 17–23 | Collection | baseline C1 (global RF) end-to-end |
| W6 | Nov 24–30 | Collection | temporal/behavioral features + VSCT scorer |
| W7 | Dec 1–7 | Collection CLOSED (Nov 30) | Wazuh integration (scorer write-back); calibration |
| W8 | Dec 8–14 | Final-week test: C1 vs C3 (+C4/C5 if smooth); McNemar + bootstrap CIs; latency/throughput | |
| W9 | Dec 15–21 | Results lock: figures, tables, deployment guide | |
| W10 | Dec 22–28 | Writing: Results + Discussion draft | |
| W11 | Dec 29–Jan 4 | Full draft; supervisor review | |
| W12 | Jan 5–11 | Revisions; submission package | |
| Buffer | Jan 12–18 | final fixes | |

## Milestones (go/no-go)

- **M1** end W1 — Wazuh dashboard shows manager; first VM boots headless
- **M2** end W2 — all agents "Active" in dashboard; one full benign regime captured
- **M3** end W3 — one labeled malicious exec found end-to-end in the Wazuh archive
  — **GATE: do not start collection until M3 passes**
- **M4** end W4 — collection runs unattended (daily scheduled batch, daily archive)
- **M5** end W6 — collection complete: all executions archived, label files complete
- **M6** end W7 — C1 reproduced; VSCT integrated in the live pipeline
- **M7** end W8 — PRIMARY RESULT computed
- **M8** end W12 — full thesis draft

## Rules

- Everything scripted; no undocumented manual console steps.
- Raw logs are immutable: pulled daily into `data/raw/YYYY-MM-DD/`.
- Labels are never hand-edited after a collection day closes; corrections go to `labels/fixups.jsonl`.
- Pre-registration freezes analysis choices **before** the final test week is touched.

## Open decisions

1. ~~Windows edition: Win10 Enterprise eval vs Server 2022 eval — decide at W2.~~
   Resolved 2026-10-17: **Windows 11 Enterprise eval 26H2** (Win10 eval retired/EOL;
   Server not needed for the chosen technique).
2. Start date confirmed: **Oct 20**.

## Progress log

- **2026-10-17 — M1 effectively closed early.** Wazuh v4.14.9 single-node deployed and healthy
  (manager / indexer / dashboard Up); `ubuntu-ep-1` + `ubuntu-ep-2` agents Active; alerts **and**
  raw archives verified end-to-end (endpoint log → manager → `archives.json` → filebeat →
  indexer `wazuh-archives-4.x-*`). Root cause of the filebeat TLS failure found and fixed
  (filebeat.yml bind-mount vs image startup script; see README notes + `04-enable-archives.sh`).

- **2026-10-17 — dashboard verified live**: admin login OK, Wazuh app live with 2 agents monitored,
  `.kibana` bootstrapped. Learned: the manager image's filebeat has an s6 `finish` hook that tears
  down all services when filebeat exits — `04-enable-archives.sh` therefore restarts the whole
  manager container (brief agent reconnect blip).

- **2026-10-17 — M2 started early (Linux side)**: `05-endpoint-workload.sh` deployed to both
  endpoints (nginx + web-log telemetry); `measure.py` added (actual eps from archives);
  first calibration smoke on ubuntu-ep-1 — medium (req 10 eps) → **22.9 eps measured**,
  low (req 0.5 eps) → **~2.9 eps measured** (sudo cascade ≈12–15 docs/invocation; no
  filebeat duplication — verified). Findings in `benign/README.md` → Calibration log.

- **2026-10-17 — M3 build-out started early (Linux side).** Provisioning scripts
  (`attacks/provision-target-linux.sh`, `attacks/provision-runner.sh`), three Linux
  playbooks + `attacks/orchestrate.py` (labels → `labels/executions.jsonl`).
  First three pilot executions — T1548.003, T1068, T1078 — all rc=0 and
  **capture_verified** in the Wazuh archive (`attacks/pilot-log.md`). Two fixes
  codified: cloud-image sshd defaults block password auth (00-vsct-lab.conf wins
  because sshd takes the first value seen), and `query_string` does not search
  `full_log` (verification uses `match_phrase` on `full_log`). A repeat series
  (r2) re-verified capture under the final targeted-watch policy — 6/6 executions
  verified; lesson: pad verification windows by a few seconds (audit docs land
  1–2 s after the orchestrator-recorded window).

- **2026-10-17 — telemetry-policy experiment (feeds thesis).** Blanket
  auid-filtered execve auditing inflated the *same* low-regime burst ~14×
  (1.30 → 18.3 eps; every benign exec = ~12–15 audit lines across two
  destinations). Policy reverted to targeted watches (`vsct_suid` /
  `vsct_finance` / `vsct_conf`); the final mapping is the `cal4` series.
  Deployment lesson: removing a rules file does not unload the runtime rule —
  the provisioner now flushes with `auditctl -D` before `augenrules --load`
  (a re-run contaminated by the stale rule measured 3.45 eps and was discarded).
  Final mapping (`cal4`): low 1.35 / low-nosudo 0.34 (1:1, no cascade) /
  medium 23.5 / high 136.1 eps — unchanged from the pre-provisioning series.

- **2026-10-17 — Windows endpoint preparation.** Win11 Enterprise eval 26H2 ISO
  downloading (resumable; ~46% as of this entry). Unattended-install assets ready:
  `vms/win-autounattend.xml` (TPM/SecureBoot bypass + labadmin + FirstLogonCommands),
  `vms/win-setup.ps1` (static .31, UTC, 4688 cmdline auditing, OpenSSH, Wazuh agent),
  `06-create-windows-vm.sh` (SATA disk / e1000e NIC for in-box drivers; VNC console).
  T1548.002 playbook written (fodhelper UAC bypass via embedded PowerShell).

- **2026-10-17 — M4 tooling started early.** `collect.py` session driver
  (loadgen + scheduled attacks + self-QC `measure.py`) validated end-to-end on
  ubuntu-ep-2: 2 executions, markers verified, QC path exercised (low mix ran at
  1.98 eps → boundary lesson → low/quiet sessions now default to the no-sudo
  clean mix). `docs/pre-registration.md` drafted: C1–C5 matrix, VSCT procedure,
  primary endpoint + decision rule, prospective power analysis — stays pending
  supervisor approval before any confirmatory scoring.

- **2026-10-17 — win-ep-1 installed; first Administrator desktop up.** The
  unattended install completed; the WinPE/oobe screens (partition gate, region,
  keyboard) still required interaction on 26H2 — driven entirely over
  `virsh send-key` + QMP mouse because the OOBE shell steals keyboard focus
  (a single-batch QMP click even left the guest button stuck down; fix: send
  move / press / release as separate calls — see `vms/send-keys.py`,
  `vms/click.py`). After the OOBE screens, the oobeSystem pass applied cleanly:
  **labadmin created (Administrators, `LabAdmin#2026`), Administrator auto-logon
  (`VSCTadm#2026`), FirstLogonCommands ran `win-setup.ps1` from the unattend CD**
  (drive `E:`; `C:\vsct\setup.log` transcript confirms). Run 1 failed only on the
  network-dependent steps because the NIC had been deliberately disconnected
  during OOBE to force the offline account path (OpenSSH install + Wazuh MSI
  download: DNS failures). Re-ran with the NIC up: OpenSSH.Server installing via
  Windows Update (slow on the shared link), Wazuh agent next. Known script bug
  fixed for the next rebuild: `win-setup.ps1` auditpol line uses the invalid
  subcategory name "Account Management" (a category, not a subcategory) → use
  `"User Account Management"`. `vms/loadgen.ps1` (Windows benign volume
  generator, mirrors the Linux design) drafted; calibration to follow once SSH
  is up.

- **2026-10-17 — win-ep-1 fully operational; T1548.002 completed end-to-end (r3 verified).**
  OpenSSH server installed/serving, static `.31` + DHCP reservation stable, Wazuh
  agent **003** Active and shipping channels (Security/System/Application/OpenSSH/
  Schtasks/Defender), audit policy fixed (`User Account Management` success+failure).
  Three iterations to get the Windows attack chain right:
  (1) **Defender censors attacks** — the behavior engine killed every launch at the
  ms-settings hijack write (`Behavior:Win32/UACBypassExp.T!gen`) and later the
  elevated payload by cmdline (`VirTool:Win32/UACBypassExp.gen!B`); path/process
  exclusions proved insufficient. Lab control adopted: Tamper Protection off (UI)
  + RTP/behavior/script/IOAV engines disabled via `Set-MpPreference`
  (`vms/win-defender-disable.ps1`) — endpoint AV auto-remediation is out of scope
  for a Wazuh-detection study.
  (2) **Auto-elevation needs an interactive window station** — SSH/secondary-logon
  processes are non-interactive; the UAC broker cannot silently elevate there, so
  fodhelper must be launched from a medium-integrity *interactive* context.
  (3) Final pattern: autologon switched to **labadmin** (medium-integrity console
  session) and the playbook positions the agent in that session via a scheduled
  task created as labadmin for itself (interactive token → medium, `WinSta0`,
  adds a genuine T1053.005 observable) → fodhelper auto-elevates → high-integrity
  payload reads the admin-only file. r3 (`20261017T200254-t1548002-win1-r3`) full
  chain verified in the archives (medium agent `%%1938` → fodhelper medium →
  fodhelper HIGH by `WIN-EP-1$` → `cmd.exe` HIGH child running the payload) and
  marked `capture_verified`. Vehicle survey (embedded-manifest audit): fodhelper/
  computerdefaults still autoElevate and fire; wsreset/AppX hijack dead on this
  build; sdclt/infdefaultinstall/DevicePairingWizard lost autoElevate. Details:
  `attacks/pilot-log.md` → "Windows pilot (T1548.002)".
  **Note for collection runs:** the technique depends on the labadmin console
  session (autologon provides it after reboots).

- **2026-10-17 — controlled reboot #1: endpoint survive-and-repair, hardening.**
  Rebooted win-ep-1 deliberately (CBS `RebootPending=True` + Store updates +
  the long-stuck `Add-WindowsCapability OpenSSH.Server` from bring-up). What
  came back by itself: labadmin autologon (console session Active), WazuhSvc
  (Running/Automatic), the network (same IP/MAC). What broke and was repaired:
  (1) **sshd service vanished** — the capability's finalization deleted the
  pre-existing service ("marked for deletion") and never registered its own;
  sshd.exe (System32, 9.5.6.2) was already `Installed` as a capability. Repair
  on the console (elevated PS via UAC click): `New-Service sshd … -StartupType
  Automatic`, start, `netsh` firewall rule for :22, network profile → Private.
  (2) **Defender re-enabled itself** — `Set-MpPreference` disables do not
  persist across reboots; added persistent **policy registry keys**
  (`…\Windows Defender\Real-Time Protection` = 1, honored with Tamper
  Protection off) and a **boot keepalive task** (SYSTEM, onstart) that re-runs
  `win-defender-disable.ps1` + starts sshd/WazuhSvc. (3) host SSH keys changed
  with the new sshd → `known_hosts` refresh + key auth re-verified
  (`~/.ssh/config` alias `win1` now works headless, needed by `collect.py`).
  All repaired state + post-boot checklist recorded in
  **`vms/win-ep-1-runbook.md`**. Host key installed for labadmin via
  `administrators_authorized_keys` (ACL-corrected).
  Note: WU/store servicing bursts (few hundred docs) appear on first boots —
  documented in the runbook (do not calibrate during a burst).
  Windows loadgen (`vms/loadgen.ps1` + `win-loadgen-run/status.ps1` helpers)
  deployed; **calibration series low/medium/high (310 s each) running**; results
  to be recorded in `benign/README.md`. `collect.py` extended for `win-ep-1`
  sessions (helper deploy, detached spawn, RUNNING/DONE polling, CSV+log pull —
  dry-runs verified). SCA note: the earlier `Resending scan results` checksum
  loop is **gone** (0 hits / 6 h manager log; the big archive bursts were
  syscollector inventory + WU servicing, not SCA) — SCA stays enabled on all
  endpoints.
  **First calibration attempt exposed two `loadgen.ps1` bugs** (fixed the same
  hour — always test the tool before trusting the series): (1) `-Regime` was
  silently ignored — `[double]$Rate = $null` coerces `$null` to `0` *before* the
  null-check, so the preset lookup never ran (fixed with
  `$PSBoundParameters.ContainsKey('Rate')`); (2) `-ArgumentList @()`-style empty
  argument lists raise a parameter-binding error — ~80% of `whoami`/`hostname`
  emissions silently counted as failures (fixed with a count-guarded call).
  Post-fix verification: `-Regime low` (8 s) → "requesting 0.5 eps", emitted 3,
  **fail=0**; `-Rate 2` (8 s) → 11 emitted, fail=0. Series restarted.
  Same block: `win-setup.ps1` hardened to the known-good end state (idempotent
  sshd-service creation with the capability gotcha, Private network profile,
  labadmin autologon), `win-preflight.ps1` extended (autologon), and a rebuild
  checklist added to `vms/win-ep-1-runbook.md`. New tool `pull-archives.py`:
  daily frozen export of `wazuh-archives-4.x-*` → `data/raw/YYYY-MM-DD/`
  (NDJSON.gz + manifest with sha256; scroll-based, smoke-tested).

- **2026-10-17 — Windows loadgen v2 + endpoint pipeline ceiling (pre-calibration
  deep-dive).** The first valid calibration series exposed a structural problem:
  the Start-Process-based emitter topped out at ~2.2–2.4 emissions/s at
  medium/high (692/756 emissions over 310 s; `Start-Process -WindowStyle Hidden`
  costs ~60 ms/call for proc children, ~0.6 s for powershell children, and a
  `powershell -NoProfile` child costs ~3.6 s end-to-end on this VM). v2 replaces
  the emitter with an Add-Type C# class (`VsctEmitter`): 1–4 proc threads spawning
  via `ProcessStartInfo{UseShellExecute=$false, CreateNoWindow=$true}` + a
  rate-capped ps thread (`-PsCap`, default 0.1/s). Four empirical facts, all
  documented in `benign/README.md`:
  (1) **conhost is spawned anyway** (444 conhost vs 446 app 4688s in a probe
  slice) — each emission = 2 Security events ≈ 2 archived docs on this build;
  (2) the agent's eventchannel ingest **saturates ~20–25 archived events/s**
  (probes generating 50–60 events/s: Security log grew ~38/s, archives accepted
  ~25/s) — and it **lags but does not lose events** (idle drain 1998 docs/133 s =
  15 eps; full-period accounting 4573 ≈ generated 4136 + baseline);
  (3) **OpenSSH kills detached children** when the session closes (sshd job
  object — the original "silent" run helper was this, and v2 was caught by it);
  the run helper now creates the child via `Win32_Process.Create` (WmiPrvSE
  parent, outside the job), verifies startup by waiting for the CSV, and passes a
  RUNNING/DONE + kill test; (4) CIM queries can take 30–60 s under load —
  status/kill helpers retry and answer UNKNOWN instead of a false DONE.
  **Design consequence (pre-registration §3):** win-ep-1 runs low (0.5) and
  medium (8 requested → ~16 measured); the **high stratum is not produced on
  Windows** (above ~20–25 eps the measured volume would be ingestion-limited).
  T1548.002 thus covers low+moderate; high-stratum characterization rests on the
  Linux techniques. `collect.py` implements the policy (WIN_REGIME_RATE; hard
  refusal for win+high). Final Windows calibration series (`calib2`, v2 emitter):
  low 0.5 → **1.05 eps** (338 docs / 323 s), medium 8 → **15.49 eps** (5003
  docs / 323 s, 1:1 accounting), 60-s saturation probe at 30 eps → 5.39 eps
  in-window / 2591 docs drained over ~5 min (emitter ceiling 21.3/s). CSVs
  archived as `benign/calib2-*.csv`; numbers recorded in `benign/README.md` and
  pre-registration §3.

- **2026-10-17 — Windows smoke session (v2 pipeline, end-to-end).** First full
  `collect.py` run on the new path: loadgen v2 spawned via the WMI-detached
  helper (LG-STARTED, 152 emissions/300 s, clean exit, CSV+log pulled), attack
  executed by the runner (rc=0, T1548.002), chain confirmed in the archives
  (schtasks pre-clean/create/run → medium agent `%%1938` → fodhelper medium
  `%%1938` → fodhelper HIGH `%%1937` + consent.exe → HIGH cmd payload → dllhost
  UAC host → cleanup), `capture_verified` set and labels synced (12 records;
  W4 in pilot-log). Two findings: (1) **T1548.002's in-window count is
  churn-dominated** — 360 events in the 34-s exec window (407 padded) vs the
  pilot-era "≈15–20" estimate, because every playbook SSH call to Windows emits
  a full logon chain plus several processes; labels are window-based per schema,
  so this enlarges the labeled set (power only grows; Appendix A updated).
  (2) **The 300-s geometry fails the low-stratum QC** (2.38 eps): ~500 fixed
  per-session events (control-plane + exec) amortize over the session window;
  at the standard 900-s duration the projection is ≈1.5 eps. Validated: the
  900-s low smoke measured **1.71 eps, in-stratum** (session
  `20261017T222726-low-win1-t1548_002`; exec `20261017T223352-…-r2` verified,
  W5 in pilot-log, loadgen 451 emissions fail=0). 900 s is the reference
  geometry for confirmatory sessions. Same geometry validated on the Linux
  path: medium T1078 session `20261017T224548-medium-ep1-t1078` QC **22.31 eps
  in-stratum** (2–50) against cal4's 23.50; exec `20261017T225418-t1078-ep1-r1`
  verified (14 `svc-backup` auth docs, pilot-log row 7); loadgen 8978
  events/900 s (syslog 6291 · web 1809 · sudo 878), fail=0. All three smoke
  sessions are pre-approval pilots, excluded from the confirmatory corpus;
  `labels/rep-counts.json` resets before confirmatory start.

- **2026-10-18 — PRE-REGISTRATION APPROVED & FROZEN (v1.0); COLLECTION STARTED.**
  [name withheld] approved the pre-registration as-is; frozen as v1.0 on
  2026-10-18 02:37:45Z (SHA-256
  `b4dae188aefecbd4f675c87db9c3cf53748bafadcff2fb102c9656ad1c273c1a`, sidecar
  `docs/pre-registration.sha256`). `labels/rep-counts.json` reset (reps restart
  at r1). Pre-flight green: all 3 agents Active, containers up, clocks ≤7 s
  skew, both Linux endpoints provisioned, Defender off + console session alive
  + WU idle on win-ep-1. Official collection launched: 45 sessions / ~21 runs
  (~3 weeks, 2–3 sessions per daily run); week blocks = session rows 1–15 /
  16–30 / **31–45 (test week)**; driver `collection/run-day.sh` +
  `collection/week-plan.tsv` + `collection/state.json`; daily raw pulls via
  `pull-archives.py`; cron 20:30 UTC. Run #1 (rows 1–3: T1548.003/T1068 low on
  ubuntu-ep-2, T1078 low on ubuntu-ep-1) started 02:41Z. Operational detail:
  `docs/collection-plan.md`. Analysis-code freeze deadline: before session #31.

- **2026-10-18 — lab hygiene note:** `virsh list --all` under `sg libvirt`
  shows no domains (clones resolve to the wrong default URI) — use
  `virsh -c qemu:///system …`; all four VMs (ubuntu-ep-1/2, attack-runner,
  win-ep-1) confirmed running under that URI.

- **2026-10-18 — run #1 done; rehearsal collision handled.** Run #1 (rows 1–3)
  finished: sessions #1/#3 in-stratum (1.37/1.16 eps) → 10 clean official
  executions; session #2 (T1068 low, ep2) QC-failed (2.51 eps) because a
  user-run M4 rehearsal (`collect-day.py --phase rehearsal`, 3 sessions
  02:37–03:32Z) overlapped it on ubuntu-ep-2 (mutual volume inflation). Per
  pre-reg §3: failed official session excluded + repeated (same-day
  replacement `official collection W1 #2-repeat`, reps r6–r10, QC 1.21 OK);
  the three rehearsal sessions excluded by design
  (`labels/exclusions.jsonl`); rep counters voided accordingly
  (`ubuntu-ep-2|t1548_003|low`→5, `win-ep-1|t1548_002|low`→0,
  `ubuntu-ep-2|t1068|low`→0). Hardening: `collect.py` single-session lock
  (`labels/.session.lock`); `collect-day.py --phase confirmatory` refuses
  (official driver stays `collection/run-day.sh`); runbook annotated
  superseded. Ops note: cron `30 20 * * *` = server-local 20:30 (= 00:30 UTC
  here); docs corrected. M4 exit criterion (unattended daily batch)
  effectively validated by the rehearsal run.

- **2026-10-18 — agent-server restart mid-run; recovered without data loss.** The
  interactive agent server (not the host) restarted at ~04:14Z, killing the run #2
  orchestrator (`run-day.sh`); the in-flight win low session #4 survived as an
  orphan and wrote a clean record (exec rc=0, **QC 1.55 eps OK**, verified against
  the archives). Verification batch closed for sessions #1, #3, #4: 11 execs
  marked; `labels/executions.jsonl` 47 records / 28 verified, runner+host SHA
  match. State reconciled (`runs_done=2, next_index=5`); batch resumed the same
  day for rows 5–7, launched detached (`setsid`) for restart immunity. Contingency
  note added to `docs/collection-plan.md`; details in `collection/CHANGELOG.md`.

- **2026-10-18 — collection day 1 complete: plan rows 1–7 valid (+`#2-repeat`).**
  All seven official sessions in-stratum (low 1.16–1.55; medium 22.83–23.0 eps);
  **31 official executions** so far, all rc=0, all archive-verified and
  `capture_verified` (labels: 62 records / 43 verified, runner+host SHA match).
  Oct 18 archive frozen (81,856 docs, sha `95abfe66…`). State
  `{runs_done: 3, next_index: 8}`; nightly cron continues with rows 8–10
  (00:30 UTC). No open collection issues; next critical-path item is the
  analysis-pipeline build + freeze before session #31.

- **2026-10-18 — alert-level baseline observation (feeds thesis motivation).**
  Why the dashboard shows no High/Critical for the attacks — by design: the
  manager runs the **stock ruleset** (empty `local_rules.xml`, no custom rules).
  Measured from the alerts index: Oct 18 = 12,007 alerts, 98.8 % level 3; day
  max = 7 (FIM); all-time max = 9 (SCA / app-error noise). In every labeled
  attack window the only alerts are ambient L3s (Linux rules 5402/5501/5502
  sudo+PAM; Windows 67027/67028 "process created"); the malicious artifacts
  themselves (`vsct_*` audit keys, fodhelper chain) produce **zero alerts** —
  they exist only in the archives. This is the pre-registration's FN premise
  (end-to-end FNR = "no alert produced anywhere in the pipeline, including
  Wazuh rule-engine misses"). No rules to be added during collection; per-stratum
  quantification belongs to the pipeline stage.

- **2026-10-18 — analysis pipeline started; Step 1 (parser + schema) done.**
  `analysis/parser.py` + `docs/analysis-schema.md`: reads the frozen
  `data/raw/*/archives.ndjson.gz` exports, endpoint-only filter, dedupe by
  `_id`, canonical records; stdlib-only; deterministic (gzip mtime=0, sorted
  keys). Validated: Oct 17 252,695/254,860 kept; Oct 18 80,731/81,856 kept
  (rest = `wazuh.manager` docs); 0 duplicate/malformed/missing-ts; output
  identity `raw = kept + skipped + dup + malformed` enforced (runner aborts
  otherwise). Oct 18 events sha256 `6ef1139d…` (re-run byte-identical), per-day
  reports carry input/output hashes. Data note for Step 2: Linux audit events
  have two ingest paths (audit.log/`auditd` + journald/`solaris_bsm`,
  ~95.8 % logical overlap); kept as separate archived documents per
  pre-registration §2 (unit = document), duplicate flag reserved for
  secondary sensitivity analyses only. Next: Step 2 — dataset builder
  (execution-window labels, strata, machine-checkable exclusions).

- **2026-10-18 — analysis Step 2 (dataset builder) done.** `analysis/dataset.py`
  produces the labeled event stream: execution windows `[t0−10 s, t1+30 s]`
  (same geometry as `verify-day.py`), trailing-5-min volume strata (measured,
  not requested; exact cross-day seeding), inclusion rule = official ∩ QC-pass
  ∩ non-rehearsal, guarded drop of excluded windows (+180 s drain guard).
  Validation: 7 included sessions / 31 executions / **0 zero-event
  executions**; Oct 18: 18,698 malicious (2,228 low / 16,470 moderate),
  53,124 benign, 6,777 excluded-session, 2,132 pre-collection; counts
  identity enforced in code. Observed (documented, paired design unaffected):
  win-low execution churn partially self-elevates its local stratum
  (249 low / 146 moderate), medium sessions have a low-stratum lead-in ramp.
  A same-ms tie bug in the rate counter was found during validation and fixed
  before commit.

- **2026-10-18 — leftover tracker saved; loose ends E1–E3 closed.**
  `docs/remaining-work.md` now tracks every remaining item (pipeline A1–A6,
  clock duties B1–B2, confirmatory C1–C2, write-up D1–D2). Loose ends:
  E1 stray `run-2026-10-18T070307Z.log` identified as a dry-run scheduler
  verification (rows 8–10) and archived; E2 replacement convention settled
  (manual `collect.py` replacement + exclusion record; `week-plan.tsv` stays
  hash-locked, no idx≥100 rows); E3 pull-failure FAIL gap documented as an
  intentional hash-lock trade-off with same-day idempotent repair via
  `pull-archives.py --date`. E4 (push to origin) decision pending user.

- **2026-10-18 — Step 4 harness built + dev-validated; analysis env pinned; E4 closed.**
  `analysis/baseline.py` implements the condition harness (C1–C5 + the
  IsolationForest comparator): session-level disjoint splits (calibration
  reserved first; `last-per-cell` selection with printed per-regime fallback
  until cells fill up), finite-sample split-conformal thresholds at the 5 %
  FP ceiling (Mondrian strata; N_min = 40 pooled shrink + flags; strict `>`
  with the tie-block conservativeness documented), event-level FNR/FP per
  volume stratum and technique, results to
  `analysis/out/<cond>-<tag>.report.json` (`"dev": true` until a test split
  exists). All six runs smoke-tested on the week-1 partial corpus (~30–60 s;
  46,814 train / 23,137 calibration events; C1 calibration FP = 5.0 %
  exactly; train–calibration gap = expected learner overfit on the tiny dev
  corpus — harness checks only). Environment: `~/.venvs/vsct-analysis`
  pinned in `analysis/requirements.txt`. E4 resolved: **local-only, no
  pushes** (user decision) — GitHub remote stays configured but unused.
  Contract documented in `docs/analysis-schema.md` (Steps 3–4). Next:
  Step 5 evaluation harness (per-event score export + paired
  McNemar/permutation + bootstrap CIs), then freeze prep (A6).

- **2026-10-18 — Step 5 evaluation harness built + dev-validated.** Per-event
  score export (`analysis/baseline.py --save-scores` →
  `scores-<cond>-<tag>.ndjson.gz`) + paired evaluation
  (`analysis/evaluate.py`): Δ = 1 − FNR_treat(low)/FNR_base(low) with the
  one-sided exact McNemar test (discordant pairs b/c) and 95 % event-level
  bootstrap CIs, per-stratum/per-technique comparisons, achieved FP vs the
  5 % ceiling, precision/recall/F1 + PR-AUC; conditions pair on the identical
  event stream (doc_id-verified positional alignment, doc_id-join fallback —
  fallback path verified with a shuffled export). Smoke-tested C4 vs C1 on
  the week-1 calibration slice (23,137 paired events): numbers reconcile
  with the C1/C4 dev reports; verdict thresholds (50 %/25 %, p < 0.05) are
  the pre-registered §8 constants. Nothing confirmatory until the freeze.
  Contract: `docs/analysis-schema.md` (Step 5). Next: nightly collection
  verification (B1/B2 — first unattended cron tonight, rows 8–10), then
  A5/A6 after week 2 closes the training corpus.

- **2026-10-18 — Steps 3–5 pipeline committed + independently cross-verified; env pinned.**
  `analysis/features.py` (Step 3), `analysis/baseline.py` (Step 4 condition
  harness C1–C5 + IF comparator), `analysis/evaluate.py` (Step 5 paired
  evaluation) committed as `b63c93f`, with the pinned venv
  (`analysis/requirements.txt`: numpy 2.5.4 / scikit-learn 1.9.1 /
  xgboost 3.4.1 / scipy 1.18.1; env `~/.venvs/vsct-analysis`). Independent
  cross-verification (analysis session, fresh runs): 6/6 conditions
  reproduce identical metric snapshots; identical inputs/vocab/params
  hashes; C4-vs-C1 stats reproduce exactly (low FNR 0.643 → 0.960,
  Δ = −0.494, CI [−0.644, −0.368], McNemar b=3 c=82, p=1.0). Determinism
  audit: sklearn RF at `n_jobs=-1` varied at machine epsilon (max 2.2e-16,
  zero decision changes) → RF/IF pinned to `n_jobs=1`; byte-identical
  re-runs verified for C1 (`1239621d…`), C2 (`0c478c77…`), IF
  (`6dd0db1e…`); XGBoost `hist` byte-identical at `n_jobs=-1` (C4
  `c28d938d…`). `docs/analysis-schema.md` carries the Step 3–5 contracts;
  `docs/remaining-work.md` gains the A6 freeze-review checklist
  (calibration-slice rule, idle-benign scope, benign-only calibration
  note, official run recipe, hash set). Next: B1 (first unattended cron
  tonight — rows 8–10), then A5/A6 once week 2 closes the training corpus.

- **2026-10-18 — A6 freeze decisions: 2/5 settled + D1 method-chapter outline
  drafted.** (i) *Idle-benign scope* — kept excluded from corpus/splits/FP
  evaluation (faithful to pre-registration §3: corpus = attack windows +
  stratified benign samples, and §7: test stream = sessions); primary
  endpoint unaffected by benign scope → no §10 entry; recorded in
  `docs/analysis-schema.md` §Step 4 ("Idle-benign scope") with the D2
  limitation note (deployment-scope FP = future work). (ii) *Benign-only
  calibration* — first §10 entry appended to the frozen pre-registration
  (clarification, pre-test-week, no outcome data used: the ≤ τ_FP ceiling is
  a benign-event claim; with pooled-class calibration the benign FP rate
  exceeds τ exactly when the malicious alert rate at the threshold < τ);
  hash chain updated — v1.0 hash retained in `docs/pre-registration.sha256`
  with the append's hash recorded alongside. Remaining A6 items:
  calibration-slice rule, official run recipe, hash set. D1:
  `docs/method-chapter-outline.md` — section-by-section drafting spec
  (testbed → threat model → protocol → Steps 1–5 → VSCT → evaluation →
  integrity → limitations inventory), mapped to frozen sources; pure writing
  from approved materials. Next: B1 tonight; then D2 limitations inventory
  pre-draft / A5 after week 2.

- **2026-10-19 — B1 incident + repair: Linux evidence pipeline restored,
  auto-upgrades frozen, pre-run guard added.** The first unattended cron run
  executed flawlessly end-to-end (state {3,8}→{4,11}, manifests, hash-lock,
  pull) — but verification found the entire Linux audit stream dead since
  Oct 18 ~06:36Z: unattended upgrades → systemd re-exec → systemd-journald
  cleared the kernel audit flag on both Linux VMs (`audit_enabled=0`;
  journald named in the audit log's own CONFIG_CHANGE record). Consequences:
  rows 8–10 unverifiable (10 Linux execs rc=0 with zero markers; Windows exec
  failed mid-way + QC 2.13) → replacements planned for Oct 19 (per E2), after
  Windows diagnosis. Repairs: `auditctl -e 1` on both VMs (end-to-end
  verified: 92 fresh auditd docs in the indexer), apt-daily timers +
  unattended-upgrades masked on lab1/lab2/runner (restore after collection
  ends), new `collection/audit-guard.sh` in the host crontab (20:15 daily;
  restores auditing, refills vsct rules, benign-probes production, logs).
  Day-1 data (rows 1–7) unaffected. No analysis-side changes; QC gains an
  expected-rate sanity note (high ≈136 eps). Next: B3 remediation (Oct 19),
  then A5 once week 2 closes.

- **2026-10-19 — A6 prep pack + D2 limitations inventory drafted; workspace
  hygiene.** `docs/run-recipe.md` fixes the exact A5 / A6 / test-week
  commands + tags + hash steps — including the leakage guard: test-week runs
  must pin `--calib-rule ids:<frozen calib sessions>` + `--test-rule
  ids:<15 test sessions>` (re-applying `last-per-cell` to the grown weeks 1–3
  corpus could pull test-week sessions into calibration). New tools (both
  smoke-tested): `analysis/calib_check.py` (benign calibration points per
  stratum on the real corpus vs N_min; prints the freeze `ids:` string; exit
  code gates) and `analysis/freeze_manifest.py` (hashes analysis code +
  requirements + vocab + the six A5 reports + score exports [embedded hashes
  cross-verified; aborts on mismatch, test-split reports, or calib-id
  disagreement] + raw manifests → `docs/analysis-code.sha256`; verified with
  `grep -v '^#' … | sha256sum -c -`). `docs/limitations-inventory.md`
  compiles the documented limitations (measurement / design / operational /
  reproducibility / scope) for D2. Workspace check: no stray/tmp files, disk
  766 GB free, venv pins load, no analysis processes; the collection side was
  mid-B3 (two ep2-high replacements executing — untouched). Cross-boundary
  note recorded in remaining-work B3: rows #9/#10 need a machine-visible
  exclusion hook (note/`qc.stratum_ok`), since `exclusions.jsonl` alone is
  human-audit only. Next: B3 completion (Windows diagnosis first), B2 daily,
  then A5 when week 2 closes.

- **2026-10-19 — Thesis-alignment review filed (objective / gap /
  contributions).** Compared the final thesis document (2026-10-18;
  §1.2–1.6, §2.8, §3.1–3.10) with the frozen pre-registration and the repo
  state → `docs/thesis-alignment.md` + tracker section F. Verdict: the confirmatory
  core (SO1/SO3, RQ1/RQ2, contributions 1–3) is fully instrumented and on
  track; sizing exceeds targets (15 executions planned per technique×regime
  vs ≥12; ~165 total vs ~100; corpus target exceeded on week-1 slices).
  Open thesis obligations, now tracked: **F1** reconcile §3.8 secondaries
  before the freeze (execution-level + cluster-robust bootstrap; end-to-end
  FNR / rule-stage misses; alert-volume vs rules); **F2** live Wazuh
  integration (§3.7) — minimal demo vs descope; **F3** operational
  feasibility (latency/throughput) + deployment guide; **F4** deviation
  table (level refinement, custom playbooks vs Caldera/ART, no Sysmon,
  marker-verified windows, external validation omitted); **F5** release/DOI;
  **F6** publication + EDU report. Per user decision: file + track only
  (no analysis changes; F1 decision due before A6).

- **2026-10-19 (later) — GitHub push resumed (E4 reversed).** User asked to
  publish the local work: yesterday's pending changes committed in the repo's
  atomic style (A6 prep pack — `run-recipe`, `calib_check`, `freeze_manifest`;
  D2 limitations inventory; thesis alignment review; tracker/schema/PLAN
  updates) and the full local history pushed to the private remote
  `natahanjr/vsct-lab` in one go. Credential scrub (inline lab passwords in
  `playbooks/`, `vms/`, `measure.py`, PLAN.md logs) remains a pre-publication
  task; repo stays private.

- **2026-10-20 — rows 11–13 night: host-reboot outage, full recovery,
  hardening.** Host rebooted 2026-10-19T16:18Z (19:18 EAT) with VM autostart
  off; the 03:15 EAT guard exited `status=1` and batch #11 (t1078 high)
  launched against dead endpoints (rc=143; no session record; stray reps
  r1–r3 unverified). #12 win-low r5 QC **3.26 eps** out-of-stratum (post-boot
  SCA churn); #13 win-medium (first) passed **16.77 eps**. Same-night
  replacements: win-low **r6** QC 1.61 (markers 8/1/3), t1078-high **r6–r10**
  QC **134.16** (svc-backup 33/34/33/33/33); `mark-verified` 11/11 → ledger
  **99 exec / 65 verified**; exclusions 10; **rows 11–13 covered**.
  Hardening: autostart on all 4 VMs + `vm-autostart.sh` `@reboot` +
  `run-day.sh` preflight (reachability + win1 interactive session; abort
  exit 4, state untouched; `plan.sha256` bumped). Next: rows 14–15 at
  03:30 EAT (00:30Z) on 21 Oct.

- **2026-10-20 (analysis) — two defects found and fixed before the freeze.**
  A review of the week-1 dev corpus surfaced (a) a **budget asymmetry** in the
  §8 primary endpoint — VSCT enforces the ≤ τ_FP ceiling *per stratum by
  construction* while the global-threshold baseline was constrained only
  *in aggregate*, so on the dev corpus the baseline reached a **49.9 %**
  benign FP rate in the low stratum at the 5 % aggregate budget and the
  comparison measured error-budget allocation rather than detection
  (Δ = −0.494); and (b) a **session-fingerprint feature** — the step3-v1
  continuous hour-of-day encoding resolved the collection session rather
  than the behaviour, giving a train FNR of 0.0000 against a held-out FNR of
  0.8836 (gap +0.88) and masking the behavioural features' real held-out
  contribution (without it: 0.7460 / 0.8384). Both were found and fixed
  **before** the test week was collected, scored or examined.

  Changes: `analysis/features.py` step3-v1 → **step3-v2** (continuous
  hour-of-day removed; coarse 4-level `temp.daypart` added; feature space
  154 → 156 keys); **new** `analysis/feature_admission.py` — a
  session-grouped admission screen that fails the freeze if a rejected
  group is still active; `analysis/evaluate.py` now computes **both**
  budget readings (`--budget aggregate|matched`, default `aggregate`) and adds
  the execution-level secondary, the execution-clustered bootstrap CI, the
  end-to-end vs ML-layer FNR view and the alert-volume proxy (score exports
  gained `exec_id` and `rule_level`); `analysis/baseline.py` exports those
  two fields. Governance: pre-registration **§10 entries 2–4** appended
  (append-only, §8 body untouched) with the hash chain extended in
  `docs/pre-registration.sha256`; the thesis document, `analysis-schema.md`,
  `remaining-work.md`, `thesis-alignment.md` and `limitations-inventory.md`
  updated to match. **Outstanding: supervisor sign-off on the three §10
  entries (tracker F7, due 2026-10-28 12:00 EAT, same deadline as F1).**

- **2026-10-25 — host idle-suspend incident on run #10; row 22 replaced
  (replacement 2); host hardening.** Seven minutes into batch #10 the host
  auto-suspended (Cinnamon idle timer, no input) and resumed 1 h 45 m later.
  Row #22 (`20261024T173005-medium-ep1-t1078`) was invalidated: rep 5 (+801 s)
  deferred ~1 h 45 m, QC window ~7,100 s → 1.47 eps out-of-stratum. On resume
  the guest `systemd-journald` aborted under its watchdog; the restart cleared
  ep1's kernel audit flag (`enabled 0`) — same mechanism as the 2026-10-18
  incident. Replacement 1 (21:20Z) ran at half volume (QC 11.68 vs 22.3
  healthy; audit decoders absent) and was excluded on telemetry integrity;
  `audit-guard.sh` repaired lab1; replacement 2 (`20261024T214308`) passed
  **QC 22.89**, 5/5 execs r16–r20, `svc-backup`=33 each. Row #23
  (`20261024T193055-low-win1-t1548_002`) clean (QC 1.55, r10, markers 8/1/3).
  Ledger **143/99**; exclusions 10 → 12; `state {runs_done:10,
  next_index:24}`; **rows 1–23 covered**. Hardening: host idle-suspend on AC
  disabled in both schemas (would also have killed the 18-hour A5/A6 window
  and test-week nights); keep AC connected, lid open. Next: rows 24–25 on
  25 Oct, then the X5 `calib_check` rerun after rows 24–26.

- **2026-10-26 — missed-night recovery (rows 24–25).** A mains outage left
  the host off 14:18–23:03 EAT on 25 Oct, so the 20:30 batch did not fire
  (host-level, not protocol). Catch-up via the official driver at
  00:01–00:37 EAT on 26 Oct: row #24 QC **132.72**, row #25 QC **133.29**,
  10/10 executions verified, ledger **153/109**, raw 2026-10-25 **266,156
  docs** (plus an updated Oct 24 pull, 59,855), `state {runs_done:11,
  next_index:26}`. Both sessions are UTC-evening day-part (recorded in
  CHANGELOG). Hardening: battery idle-suspend and lid-close-AC now
  `nothing`. Next: rows 26–27 at 20:30 EAT today — row 26 is the ep1 audit
  canary (~134 eps expected; ~67 means run `audit-guard.sh`).

- **2026-10-27 — second missed night (rows 26–27); mains outage; lab paused.**
  Host was shut down 20:11 EAT on 26 Oct and off until 03:04 EAT on 27 Oct;
  a 03:06–06:04 lid-close sleep on battery left win1 3 h behind. At 06:07
  EAT the mains was still off, battery 52 % and falling ~2 %/min; all four
  guests were shut down gracefully and a watchdog will power the host off
  cleanly at 12 %. `state {runs_done:11, next_index:26}`; rows 26–30
  outstanding. Recovery: morning rows 26–27 + evening 28–30 if power returns
  early, otherwise all five from 20:30 (freeze 22:00 → Wed 18:00). Test week
  remains Wed 28 Oct 20:30. win1 clock re-check before any Windows session.

- **2026-10-27 06:12 EAT — row 26 run on battery; audit canary PASSED.**
  AC still undetected; only lab1 + attack runner up. QC **133.52** eps,
  r11–r15, 5/5 verified; labels 158 executions / 114 verified. UTC-night
  slot (03:12–03:25Z) deviation logged. State manually advanced to
  `next_index: 27` (runs_done 11). AC still offline at close; 12 % poweroff
  watchdog armed.

- **2026-10-27 06:32 EAT — row 27 run on battery; clean.** Win1 booted with
  **4 s** clock skew (suspend drift gone), guard green on win1/lab1 (lab2
  off). QC **1.93** eps, rep r11, 1/1 verified, markers 8/1/3; UTC-night
  slot deviation logged. Labels 159 executions / 115 verified. State
  `next_index: 28` (runs_done 11). AC still offline; all guests shut down
  to preserve the pack; rows 28–30 wait for AC (or tonight's 20:30 cron).

- **2026-10-27 15:20/15:39/15:56 EAT — rows 28/29/30 run on AC; all clean.**
  QC 16.76 / 1.68 / 1.44 eps; reps r6–r13; 5+1+1 verified; markers 8/1/3.
  Labels 166 executions / 122 verified. State `next_index: 31` (runs_done 11).
  **Week 2 collection complete** (rows 1–30). A5/A6 freeze opens tonight;
  tonight's 20:30 cron paused to keep Wed 20:30 test week fixed.
  X5 `calib_check` now runnable (rows 24–26 verified).
