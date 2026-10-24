# VSCT official collection — operational plan

**Status: ACTIVE** (started 2026-10-18; pre-registration v1.0 frozen).
This file is the execution schedule implementing pre-registration §3–§7. It is
collection-side tooling, not protocol text; changes to *this* file during weeks
1–2 are logged in `collection/CHANGELOG.md` with rationale and impact.

## Driver and cadence

- `collection/run-day.sh` processes the next *n* sessions from
  `collection/week-plan.tsv`, then pulls raw archives
  (`pull-archives.py`; yesterday + today → `data/raw/YYYY-MM-DD/`).
- Pacing: `n = ceil(remaining / (21 − runs_done))`, state in
  `collection/state.json` → the 45-session schedule completes over ~21 runs
  (~3 weeks) and self-corrects after missed or failed runs.
- Cron: daily at 20:30 server-local time (≈00:30 UTC on this host; unattended);
  manual invocation is equivalent.
- One session at a time; 30 s gap between sessions; single-instance lock.

## Schedule (45 sessions, ~3 weeks)

| Week block (session rows) | Purpose |
|---|---|
| Week 1 (rows 1–15) | training |
| Week 2 (rows 16–30) | training (+ calibration slice drawn from weeks 1–2) |
| Week 3 (rows 31–45) | **test week** — final collection week, scored once |

| Technique | Endpoint | Per week | Execs/regime after 3 weeks |
|---|---|---|---|
| T1548.003 | ubuntu-ep-2 | 1 session per regime (K=5) | 15 (per regime) |
| T1068 | ubuntu-ep-2 | 1 session per regime (K=5) | 15 (per regime) |
| T1078 | ubuntu-ep-1 | 1 session per regime (K=5) | 15 (per regime) |
| T1548.002 | win-ep-1 | 5 low sessions (K=1) + 1 medium session (K=5) | 15 low / 15 medium |

Protocol requires ≥12 executions per technique per regime; the margin above 12
absorbs QC exclusions. High is not produced on Windows (pre-registration §3
mapping note).

**Why K=1 for T1548.002 low:** each Windows execution carries ~360 in-window
events (attacker SSH-session churn); a second execution in the same session
would push the QC above the <2 eps gate (measured: K=1 ⇒ 1.71 eps,
in-stratum).

## Quality control and contingencies

- Session QC (stratum gate) runs in `collect.py`; a session that fails is
  excluded and **repeated** (pre-registration §3) as an extra documented
  session for the same cell: run it via `collect.py` with a
  `--note "official collection W1 replacement for <session_id> …"` and list
  the exclusion in `labels/exclusions.jsonl`. The 45-row week plan stays
  fixed; replacements are additional sessions of record, not new plan rows.
- Hard failures (rc ≠ 0) are logged; same replacement rule.
- Host restart / orchestrator interruption: the state file resumes the schedule
  on the next run. If the interactive agent server restarts mid-batch, the
  orchestrator (`run-day.sh`) and its `tee` may die while the in-flight session
  survives as an orphan and still writes its record — before resuming, verify
  both locks are free (`labels/.session.lock`, `/tmp/vsct-collection.lock`),
  check `state.json`, and reconcile `next_index` to the first uncollected row
  (worked example: CHANGELOG 2026-10-18T04:30Z).
- Endpoint availability / batch preflight (2026-10-20): all four VMs are
  `virsh autostart`-enabled and `collection/vm-autostart.sh` runs on host
  `@reboot`; `run-day.sh` now checks, before any session, that every endpoint
  needed by the batch plus the attack runner are SSH-reachable and that win1
  has an active interactive session. On failure it aborts the batch (exit 4)
  and leaves `state.json` untouched. `collection/plan.sha256` was bumped for
  this patch (CHANGELOG 2026-10-20).
- Windows Update bursts: check `TrustedInstaller` before Windows sessions (see
  runbook); no session during a servicing burst.
- No collection-side change at the W2→W3 boundary (pre-registration §9).

## Verification workflow (per run)

1. `collection/verify-day.py --since <run start>` → per-execution archive hits
   (technique markers over `[t0 − 10 s, t1 + 30 s]`).
2. Executions showing the expected evidence → `mark-verified.py` on the runner
   → `./sync-labels.sh` pulls the runner labels back atomically (host labels are
   the source of truth; runner/host SHA-256 must match afterwards).
3. Session records (QC eps, loadgen summary) accumulate in
   `labels/collections.jsonl`; loadgen CSVs/logs in `labels/loadgen-csv/`.
4. Raw archives in `data/raw/` are immutable; never edited.

## Freeze deadlines

- **Analysis code** (feature extraction, training, calibration, scoring,
  statistics): frozen + hashed **before session #31** (test week). Hash file:
  `docs/analysis-code.sha256` (created when the pipeline lands).
- Calibration-sampling rule: sized for ≥ 40 low-stratum points; frozen with the
  analysis code, before the test week.

## Exclusions and phase markers

Confirmatory corpus inclusion rules (machine-checkable):

- a session is **excluded** when its record note carries `phase=rehearsal`
  (pipeline rehearsals; pre-registration §3), or when
  `qc.stratum_ok == false` (stratum self-QC gate);
- the dataset builder must drop an excluded session's executions *and* its
  session window (no benign sampling from excluded windows).

Known exclusions (canonical list, machine-enforced by `analysis/dataset.py`
since `step2-v2`: `labels/exclusions.jsonl`):

| Session | Kind | Reason |
|---|---|---|
| 20261018T023730-low-ep1-t1548_003 | rehearsal | excluded by design |
| 20261018T025432-low-ep2-t1548_003 | rehearsal | excluded by design; also QC 2.39 (overlap) |
| 20261018T031537-low-win1-t1548_002 | rehearsal | excluded by design; also QC 2.61 |
| 20261018T030132-low-ep2-t1068 | confirmatory | QC 2.51 out-of-stratum — concurrent rehearsal load; repeated same day — replacement `official collection W1 #2-repeat` (03:50–04:06Z, reps r6–r10, QC 1.21 OK) |
| 20261019T003001-low-win1-t1548_002 | confirmatory | no interactive session at run time (servicing cleared autologon; rc=1; QC 2.13) — repeated: replacement 1 excluded on volume (3.89), repeat 2 launched 2026-10-19T05:04:41Z |
| 20261019T004756-high-ep2-t1548_003 | confirmatory | zero archive evidence (kernel auditing cleared by auto-upgrade); QC 67.32 half-rate — replacement verified 134.08 eps (5/5 execs) |
| 20261019T010539-high-ep2-t1068 | confirmatory | zero archive evidence (same audit outage); QC 67.47 — replacement verified 134.04 eps (5/5 execs) |
| 20261019T044126-low-win1-t1548_002 | confirmatory | attack execution rc=0 (chain fired) but QC 3.89 out-of-stratum (post-reboot churn) — repeat 2 `20261019T050441` passed (QC 1.56, evidence verified) |
| 20261020T003941-low-win1-t1548_002 | confirmatory | QC 3.26 out-of-stratum (post-reboot SCA churn; win1 only ~4 min past boot after the host-reboot rescue) — replacement `20261020T024758` verified (QC 1.61; 1/1 execs, markers 8/1/3) |
| 20261020T003002-high-ep1-t1078 | confirmatory | aborted at launch — VMs offline after host reboot (no autostart); killed rc=143, no record; stray reps r1–r3 unverified — replacement `20261020T030524` verified (QC 134.16; 5/5 execs, r6–r10) |
| 20261024T173005-medium-ep1-t1078 | confirmatory | host idle-suspend froze the batch mid-session (20:36–22:21 EAT); rep 5 deferred ~1 h 45 m and the QC window stretched → 1.47 eps out-of-stratum — excluded per §3 (reps r6–r10 void); replacement 1 excluded on telemetry integrity; replacement 2 `20261024T214308` verified (QC 22.89; 5/5 execs, r16–r20, markers 33 each) |
| 20261024T212016-medium-ep1-t1078 | confirmatory (replacement 1) | in-stratum by rate (11.68 eps) but half the healthy event volume — ep1 kernel audit flag cleared when `systemd-journald` restarted after the host-suspend resume; audit decoders absent from the window — excluded as telemetry-integrity failure (2026-10-19 precedent); replacement 2 `20261024T214308` verified (QC 22.89; 5/5 execs, r16–r20) |
