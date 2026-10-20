# Remaining work tracker (VSCT thesis)

Status snapshot as of **2026-10-18** (analysis session). This file tracks
every leftover item to thesis completion; tick items off as they close.
Scope split reminder: `analysis/` + shared docs = analysis session;
`collection/` + `labels/` = collection session (official collection only via
`collection/` driver).

## A. Analysis pipeline (needs user approval to start)

- [x] **A1 — Step 3 bookkeeping**: Step-3 section in `docs/analysis-schema.md`,
  PLAN.md entry, commit `analysis/features.py` + `features.vocab.json`.
  (Feature code itself is built & validated: Oct 17 252,695 + Oct 18 80,731
  events, 154-key feature space, 77 MB peak RSS, deterministic.)
  *2026-10-18: schema section + PLAN entry in place; code files on disk;
  commit parked under the local-only decision (E4). Note: the vocab lives in
  `analysis/out/` (gitignored) — regenerated + hashed at freeze (A5/A6).*
  *2026-10-18 (later): **committed** together with Steps 4–5 (see below).*
- [x] **A2 — pinned venv**: **done 2026-10-18** — `~/.venvs/vsct-analysis`
  (Python 3.12): scikit-learn 1.9.1, xgboost 3.4.1, numpy 2.5.4, scipy 1.18.1
  (+ joblib/narwhals/threadpoolctl/cloudpickle; `nvidia-nccl-cu13` is
  xgboost's declared dependency, unused on CPU); pinned in
  `analysis/requirements.txt`.
- [ ] **A3 — Step 4 (learners + calibration)**: RF / XGBoost / IsolationForest;
  calibration slice from weeks 1–2 (frozen rule: ≥40 low-stratum points);
  Mondrian VSCT thresholds; conditions C1–C5.
  *2026-10-18: `analysis/baseline.py` built + smoke-validated on the week-1
  corpus — all six runs (C1–C5 + IF); session-level splits, calibration
  reserved first; finite-sample split-conformal thresholds at τ = 5 %
  (strict `>`), N_min = 40 pooled shrink + flags; event-level FNR/FP per
  stratum + technique; dev reports in `analysis/out/`; contract documented
  in `docs/analysis-schema.md` §Step 4. Remaining: freeze the
  calibration-slice rule; full-corpus re-run after A5.*
  *2026-10-18 (later): **independently cross-verified** (analysis session) —
  all six conditions re-run from scratch: 6/6 identical metric snapshots,
  inputs/vocab/params hashes identical. Determinism audit found sklearn RF
  `n_jobs=-1` varies at machine epsilon (max 2.2e-16, zero decision diffs);
  RF/IF pinned to `n_jobs=1` for bitwise-reproducible exports (XGBoost
  `hist` already byte-identical), re-verified.*
- [ ] **A4 — Step 5 (evaluation)**: FNR at fixed FPR, McNemar exact tests,
  bootstrap CIs, stratum-wise comparisons; validated on weeks 1–2 only.
  *2026-10-18: built + dev-validated — `analysis/baseline.py --save-scores`
  exports per-event score/decision streams (`scores-<cond>-<tag>.ndjson.gz`);
  `analysis/evaluate.py` pairs two conditions on the identical stream
  (doc_id-verified positional alignment; doc_id-join fallback), computes
  Δ = 1 − FNR_treat(low)/FNR_base(low) with the one-sided exact McNemar test
  + 95 % bootstrap CIs, per-stratum/per-technique comparisons, achieved FP
  vs the 5 % ceiling, PR-AUC. Smoke: C4 vs C1 on the week-1 calibration
  slice (23,137 paired events; fallback path verified with a shuffled
  export). Remaining: full-corpus validation after A5 — nothing confirmatory
  until the freeze.*
  *2026-10-18 (later): **independently cross-verified** — reproduce from the
  fresh exports gave the identical primary line (low FNR 0.643 → 0.960,
  Δ = −0.494, CI [−0.644, −0.368], b=3 c=82, p=1.0, positional pairing).*
- [ ] **A5 — regenerate at freeze**: vocab + features currently built from
  Oct 18 (only training-status day so far); rebuild from **all** weeks 1–2
  train days once week 2 collection completes. *Timing (2026-10-20): the A5
  window opens after batch #13 on **Wed 2026-10-28 ~04:30 EAT**; checklist,
  gates, and commands in `docs/a5-a6-runsheet.md`.*
  *2026-10-20 12:40 EAT — **rehearsal run** (`docs/a5-rehearsal-20261020.md`):
  the whole §1a–§1c chain was executed on the partial corpus (rows 1–13,
  915k raw events) and the gates pass — parser clean on 4 days, dataset
  `exclusions_file_only=[]` / `zero_event_execs=[]` /
  `unverified_included_execs=[]` / per-day
  `audit_malicious_in_excluded_window=0`, QC strata healthy (low 1.16–1.61,
  medium 22.8–23.0, high 134.0–134.2, no half-rate values), vocab rebuilt
  over 502,862 events with caps identical to the dev vocab. Runtime ~25 min
  (estimate confirmed). **One blocker found:** `calib_check` FAILs on the
  partial corpus because `last-per-cell` skips singleton cells (high stratum
  = 0 calibration points); expected to PASS on the full plan, but it makes
  the gate depend on rows 16–28 landing — load-bearing rows per stratum
  documented in the run sheet + rehearsal note. Also: the Oct-18 raw archive
  was superseded by the 19 Oct catch-up pull, so the A5 "identity check" must
  be a re-run identity, not a comparison with the Oct-18 hashes.*
- [ ] **A6 — code freeze before session #31 (boundary batch #14, Thu
  2026-10-29 03:30 EAT)**: sha256 all analysis code + calibration rule into
  `docs/analysis-code.sha256`. *Hard stop Wed 28 Oct 23:00–03:00 EAT; the
  earlier "~Oct 26" estimate was superseded by the actual pacing.*

### A6 freeze-review checklist (surface before hashing)

- [ ] **Calibration-slice rule**: confirm the harness default `last-per-cell`
  over (technique, regime, agent) on the full weeks 1–2 corpus — every
  stratum (incl. high) needs ≥ 40 benign calibration points, or an accepted
  shrinkage+flag rationale; freeze the exact `--calib-rule` string used.
  *2026-10-19: checker ready — `analysis/calib_check.py` (benign points per
  stratum on the real corpus; prints the exact freeze string
  `--calib-rule ids:<...>`; exit 0/1 gates). Leakage note (important):
  test-week runs must pin `ids:<frozen list>` — re-applying `last-per-cell`
  to the grown weeks 1–3 corpus could pull test-week sessions into
  calibration. See `docs/run-recipe.md` §4.*
- [x] **Idle-benign scope** — *decided 2026-10-18: keep excluded.* Faithful
  to §3 (corpus = attack windows + stratified benign samples) and §7 (test
  stream = sessions); primary endpoint unaffected by benign scope → no §10
  entry. Recorded in `docs/analysis-schema.md` §Step 4 ("Idle-benign
  scope"); FP-scope limitation noted for D2 (deployment-scope estimate =
  future work).
- [x] **Benign-only calibration note** — *settled 2026-10-18*: clarification
  appended to pre-registration §10 (first entry; hash chain updated in
  `docs/pre-registration.sha256` — v1.0 hash retained, append hash next to
  it). Rationale: the ≤ τ_FP ceiling is a benign-event claim; benign-only
  conformal quantiles enforce it directly; pooled calibration exceeds τ on
  benign events exactly when the malicious alert rate at the threshold < τ.
  No endpoint change (pre-test-week, no outcome data used).
- [x] **Official run recipe** — *drafted 2026-10-19: `docs/run-recipe.md`* —
  exact A5 commands (parser → dataset → `features.py --build-vocab` →
  calib_check → six runs, tag `w12` → paired stats), the A6 freeze step, and
  the post-freeze test-week scoring (tag `test`; pinned `--calib-rule
  ids:<frozen>` + `--test-rule ids:<15 test sessions>`; hash check first;
  weeks 1–2 feature-hash spot-check). Reports + score exports + stats all
  covered by the freeze manifest (see hash-set item).
- [ ] **Freeze vs. pacing boundary (row 30/31)**: per current pacing the last
  week-2 session (row 30) and the first test session (row 31) fall in the
  *same* nightly batch (~Oct 28 if no night is missed — re-check after any
  missed night; pacing self-corrects and shifts batch boundaries). Decide at
  the A5 window, before that batch: **(a) preferred** — run row 30 as a
  documented early manual session (`collect.py`, `--note` official, state
  bumped, CHANGELOG entry) so A5 + freeze complete on the complete weeks 1–2
  corpus and the ≥ 40-calibration-points check is exact; **(b) fallback** —
  freeze with weeks 1–2 through row 29, log the difference (row 30 still
  joins training at run time; the calibration-rule confirmation is then
  approximate).
  *2026-10-20: decision drafted — `docs/a5-a6-runsheet.md` §1 recommends
  option (a): run row 30 manually **after batch #13** (Wed 28 Oct ~04:30
  EAT), set `next_index = 31` and leave `runs_done = 13`, so the driver still
  packs 2 rows/night (15 rows over 8 remaining runs) and the test week ends
  Thu 5 Nov EAT; option (b) remains the fallback if row 30 cannot run. Re-check
  after any missed night before executing.*
- [x] **Hash set** — *tool ready 2026-10-19: `analysis/freeze_manifest.py`* —
  hashes `analysis/*.py` + `requirements.txt` + `features.vocab.json` + the
  six A5 run reports + their score exports (embedded `scores_file.sha256`
  cross-verified; aborts on mismatch, on reports with a test split, and on
  `--calib-ids` ≠ the reports' own calibration sessions) + `data/raw/*/manifest.json`;
  records calibration rule/ids and learner params as comments; output is
  `sha256sum -c`-compatible (`grep -v '^#' docs/analysis-code.sha256 |
  sha256sum -c -`). Executed once, at A6.

## B. Collection (clock-driven; verification only)

- [x] **B1 — first unattended cron run** (2026-10-19 00:30Z, rows 8–10):
  **machinery verified end-to-end** — `cron.log` created by the scheduler,
  state → `runs_done:4 / next_index:11`, `data/raw/2026-10-19` pulled (132,290
  docs), hash-lock + pull clean, three sessions ran unattended. **Content
  incident found and repaired** (kernel auditing had been cleared on both
  Linux VMs by systemd-journald during an auto-upgrade + systemd re-exec on
  2026-10-18 ~06:36Z): sessions #9/#10 have zero archive evidence and #8
  failed on the Windows side → all three need replacement (B3). Repair +
  prevention done 03:11–03:15Z; full write-up in `collection/CHANGELOG.md`.
- [ ] **B2 — daily cron verification** (~15 min/day until collection ends
  ~Oct 31): QC gates 1.1–1.6 (low) / 22–24 (moderate) **+ expected-rate
  sanity** (high ≈136 eps, medium ≈23, low ≈1.3 — a "passing" stratum value
  at half the expected rate means a missing audit cascade: check
  `collection/logs/audit-guard.log`), single driver, hash-lock check
  (`plan.sha256`), `data/raw` manifests for expected dates, grep run log for
  pull errors (see E3); confirm the 20:15 audit guard ran with status=0.
  *2026-10-20 06:30 EAT (03:30Z) — rows 11–13 night recovered (full write-up:
  `collection/CHANGELOG.md` 2026-10-20T03:30Z): host reboot 19:18 EAT left VMs
  off (autostart disabled) → #11 aborted rc=143 (stray r1–r3 unverified);
  #12 win-low r5 QC 3.26 out-of-stratum (post-boot SCA churn); #13 win-medium
  accepted (16.77 eps). Replacements verified: win-low r6 QC 1.61 (markers
  8/1/3), t1078-high r6–r10 QC 134.16 (svc-backup 33/34/33/33/33);
  mark-verified 11/11 → ledger 99 exec / 65 verified; exclusions 10;
  **rows 11–13 covered**. Hardening: `virsh autostart` on all 4 VMs +
  `collection/vm-autostart.sh` (@reboot) + `run-day.sh` preflight (aborts
  exit 4 if endpoints/runner unreachable or win1 has no active session;
  `plan.sha256` bumped). Watch: `win-freeze-wu.ps1` logs
  `Disable-ScheduledTask ... Access denied` for some tasks while the final
  state is `wusvc=ok`. Next: rows 14–15 at 03:30 EAT (00:30Z) on 21 Oct.*
- [x] **B3 — remediate rows 8–10** (Oct 19, before the 20:30 cron; rows 12–13
  that night are Windows — the fix must land): (i) Windows root cause FOUND
  (Oct 19 triage): servicing restarts 18:59–19:06Z Oct 18 cleared autologon
  (`AutoAdminLogon` 1→0, `DefaultPassword` removed) → no interactive labadmin
  session → the agent never ran (only `schtasks` wrappers in telemetry, no
  proof file, rc=1). Fix: restore autologon + password, freeze Windows
  Update, reboot + post-boot health check, mechanism repro
  (`vms/win-fodhelper-repro.ps1`), live UAC test. (ii) Linux replacements
  (ep2-high t1548_003, ep2-high t1068) run 2026-10-19 ~03:2xZ — verify
  evidence on completion; run the win replacement (win-low t1548_002 K=1)
  after the fix. (iii) verify evidence → `mark-verified` → sync;
  (iv) exclusion entries + rep-counter voiding for the three failed cells;
  (v) extend the pre-run guard to cover Windows session state
  (autologon / `query user` Active / Defender off).
  *2026-10-19 03:30Z (analysis session; the two ep2-high replacements were
  live at check time): cross-boundary note for step (iv) — the machine
  inclusion rule (`analysis/dataset.py`) reads only
  `labels/collections.jsonl` (note prefix / `qc.stratum_ok` /
  `phase=rehearsal`); `labels/exclusions.jsonl` is human-audit only. Rows
  #9/#10 (QC-ok, zero evidence) need a machine-visible exclusion hook
  (e.g. `qc.stratum_ok: false` with the reason in the note/exclusion entry),
  or they stay in the corpus and trip the `exclusions_file_only` audit.
  Row #8 is already machine-excluded (QC 2.13 / stratum_ok false).*
  *2026-10-19 05:25Z (collection session): B3 close-out part 1 — (i) Windows
  fix validated (attack chain rc=0). (ii) row-8 replacement 1 excluded on
  volume (3.89 eps, post-servicing churn; evidence ran clean); **repeat 2 in
  flight** (launched 05:04:41Z). (iv) exclusion entries for #8/#9/#10
  originals + repl-1 written (`labels/exclusions.jsonl`; mirror updated in
  `docs/collection-plan.md`); rep bookkeeping resolved as monotonic
  continuation, no reset (void ranges in CHANGELOG) — the machine-visible
  hook for #9/#10 is analysis-side and unblocked by the now-complete
  exclusions list. Open: repl-2 outcome → verify/mark/sync; Windows pre-run
  guard extension (step v).*
  *2026-10-19 05:26Z: **repeat 2 PASSED** — `20261019T050441-low-win1-t1548_002`
  (r4) QC 1.56 eps OK; exec rc=0, evidence verified (8/1/3); mark-verified
  1/1 + sync SHA match; **row 8 covered — rows 1–10 complete and verified**.
  (v) closed too: Windows guard branch landed + tested green
  (`2026-10-19T04:42:44Z guard done status=0`), committed in the B3
  close-out commit; WU-freeze script + runbook included. B3
  collection-side **complete**; open remains: #9/#10 machine hook
  (analysis side).*
  *2026-10-20 06:50 EAT: **#9/#10 machine hook CLOSED** — `analysis/dataset.py`
  (`step2-v2`) now treats `labels/exclusions.jsonl` as authoritative for
  inclusion. Rebuild audit: `exclusions_file_only = []`; #9/#10 absent from
  `included_sessions`; aborted row-11 attempt reported separately as
  `exclusions_file_no_record` (no record); Oct 17–18 event outputs
  byte-identical. A5 applies the hook to the full weeks 1–2 corpus.*

## C. Confirmatory phase (gated on test week)

- [ ] **C1 — test-week run**: frozen pipeline on rows 31–45 (~Oct 31);
  C1–C5 comparison (VSCT vs global thresholds). No code changes after A6.
- [ ] **C2 — results**: tables/figures, significance tests, deviation audit
  vs pre-registration §10.

## D. Write-up

- [ ] **D1 — method chapter**: testbed, protocol, VSCT definition, feature
  pipeline (Steps 1–5).
- [ ] **D2 — results chapter + limitations**: stratum self-elevation ramp,
  dual-ingest document counting, instrumentation-key exclusion, Windows
  OpenSSH `sshd_<pid>` virtual users, uncapped exec-token family, etc.
  (all already documented in `analysis-schema.md` / this file).
  *2026-10-19: first inventory drafted — `docs/limitations-inventory.md`
  (measurement / design-statistics / operational / reproducibility / scope,
  each source-referenced; updated post-A5 and post-test-week).*

## E. Loose ends — RESOLVED (dispositions documented)

- [x] **E1 — stray log** `collection/logs/run-2026-10-18T070307Z.log`:
  identified as a `--dry-run` scheduler verification (rows 8–10 selected,
  no sessions started, no state change, lab untouched); committed to git.
- [x] **E2 — week-plan "idx ≥ 100" replacement convention**: settled by
  documentation, no code change. Replacements are run manually via
  `collect.py run --note "official collection W<N> replacement for
  <session_id> …"` and recorded in `labels/exclusions.jsonl`
  (`docs/collection-plan.md` §QC). The 45-row `week-plan.tsv` stays fixed —
  it is covered by `collection/plan.sha256`, so adding rows would break the
  hash lock. `run-day.sh` lookup unchanged (never sees replacement rows).
- [x] **E3 — pull failures don't set FAIL**: documented limitation, no patch.
  `plan.sha256` covers `run-day.sh` + `week-plan.tsv`; patching the driver
  mid-experiment would break the frozen-collection-driver property.
  Mitigations: (i) pull output lands in the run log / `cron.log`; (ii) daily
  QC (B2) verifies `data/raw` manifests exist for the expected dates;
  (iii) missed pulls are repaired same-day idempotently with
  `./pull-archives.py --date YYYY-MM-DD` (no locked file touched).
  *If the project ever decides to patch: one-line rc check + documented
  `plan.sha256` bump + CHANGELOG entry — requires explicit user approval.*
- [x] **E4 — push decision**: 2026-10-18 — local-only ("forget about
  push"). **Reversed 2026-10-19**: GitHub pushes resumed to the private
  remote `natahanjr/vsct-lab`; pending work is committed in atomic style and
  pushed at session close. Credential scrub before any public flip remains a
  pre-publication task (inline lab passwords in `playbooks/`, `vms/`,
  `measure.py`, and PLAN.md log lines).

## F. Thesis alignment / scope completion (surfaced 2026-10-19)

Full review: `docs/thesis-alignment.md` — based on the final thesis document
(2026-10-18; objective scorecard, gap mapping, contributions, deviation-table
seed). The confirmatory core (SO1/SO3, RQ1/RQ2, contributions 1–3) is on
track; the following thesis obligations still need a decision or delivery:

- [ ] **F1 — Reconcile evaluation secondaries with thesis §3.8** (decide
  **before** the A6 freeze): the thesis tests at *execution* level with
  cluster-robust bootstrap CIs (event-level descriptive); pre-reg v1.0 froze
  the *event-level* test (supervisor-approved). Recommended: add
  execution-level descriptive + cluster-robust bootstrap **and** the
  outstanding §8 secondaries (end-to-end FNR / rule-stage misses;
  alert-volume reduction vs rule-based Wazuh — dataset already carries
  `rule_level`/`rule_id` and `exec_ids`) via a §10 entry — primary endpoint
  untouched. Otherwise: document the refinement in the deviation table.
  *2026-10-20: draft filed — `docs/f1-secondaries-plan.md` (exact §10 row,
  proposed pre-reg Appendix B definitions, implementation plan, feasibility
  observation, sign-off block); decision due **2026-10-28 12:00 EAT**.*
- [ ] **F2 — Live Wazuh integration (SO2; thesis §3.7)**: alert
  ingestion → scoring → calibrated decision → enriched alert (broker +
  Python microservice + API write-back with ATT&CK annotations). Not built
  (`pipeline/` empty; old PLAN W7). Supervisor decision: minimal write-back
  demo vs descope (offline reference implementation + integration guide).
  *2026-10-20 12:45 EAT — **options memo drafted**
  (`docs/f2-options-memo.md`): A = descope to an offline reference
  implementation + integration guide (~1 day, floor, always done);
  **B = minimal live write-back demo, one technique path + one endpoint
  (~2–3 days, recommended)**; C = full pipeline + sustained-rate benchmark
  (~1–2 weeks, not recommended — timeline risk). Decision needed by
  **2026-10-28 12:00 EAT** so anything to be frozen is in scope; hard
  fallback trigger: demo not running by that date → revert to A. Option A
  is the floor either way and the fallback defense position is a *scope*
  deviation (deviation-table row 3), not a failed claim. Nothing in the
  demo touches the frozen artifacts (hash check per scoring call) or the
  collection path (additive only).*
- [ ] **F3 — Operational feasibility + deployment guide (SO4)**: end-to-end
  latency p95 < 100 ms, sustained ≥ 500 eps, CPU/memory overhead on the
  reference machine (pre-reg §8 acceptance; detection and write-back paths
  measured separately — thesis Table 3.2); EDU deployment & integration
  guide. Decision tied to F2; measurement runs **post-freeze** (cannot alter
  the frozen analysis).
- [x] **F4 — Deviation table** (defense-ready; feeds D1/D2): **drafted
  2026-10-20 12:40 EAT** — `docs/deviation-table.md` (12 rows, each with the
  thesis/pre-reg reference, what was done instead, rationale, impact on the
  primary endpoint, and a `declared` / `pending` status). Seed rows:
  `docs/thesis-alignment.md` §4. Cross-check rules are in the file itself
  (every `pending` row must be closed or moved into a D2 limitation; every
  `declared` row must appear in both the D1 section and the D2 limitations
  inventory; the table is append-only after the A6 freeze). Rows 1–2 (the
  pre-reg ↔ thesis statistical-level reconciliation) tie to F1; rows 3–4 tie
  to F2/F3; row 12 (credential scrub) is a post-test-week pre-publication task.
  *Remaining: supervisor review + the two sign-offs (F1 by 28 Oct 12:00 EAT,
  F2 scope).*
- [ ] **F5 — Release package** (post-thesis): reference implementation,
  testbed automation, labeled data (institutional approval), docs; DOI
  (e.g. Zenodo). Gated by the local-only decision (E4) until publication.
- [ ] **F6 — Publication + EDU recommendation report** (thesis §1.5):
  ≥ 1 peer-reviewed publication; practical report for EDU's SOC environment.

---
Last updated: 2026-10-19 (analysis session) — A6 prep pack done: official run
recipe drafted (`docs/run-recipe.md`; incl. the calibration-pinning leakage
guard), calib checker (`analysis/calib_check.py`) and freeze-manifest tool
(`analysis/freeze_manifest.py`) built + smoke-tested; D2 limitations
inventory drafted (`docs/limitations-inventory.md`). Freeze-review checklist:
4/6 settled (idle-benign scope; benign-only calibration §10 note; run recipe;
hash set) — calibration-slice rule and the row 30/31 pacing decision remain
for the A5 window (~Oct 25). B2 continues daily; B3 replacements were live
during this check (analysis side untouched). Thesis-alignment review filed:
`docs/thesis-alignment.md` + new tracker section F (F1 §3.8 secondaries
reconciliation before the freeze; F2 live integration decision; F3 feasibility
+ guide; F4 deviation table; F5/F6 release & publication). Push resumed
2026-10-19 (E4 reversed — repo remains private).

Last updated (2026-10-20, 06:35 EAT): B2 note added for the rows 11–13
recovery; `run-day.sh` preflight landed and `collection/plan.sha256` bumped
(documented in `collection/CHANGELOG.md`); repo pushed to the private remote.
*2026-10-20 07:20 EAT: #9/#10 machine hook closed (`analysis/dataset.py`
`step2-v2` — `labels/exclusions.jsonl` authoritative for inclusion;
`exclusions_file_only=[]`, dev event outputs byte-identical); F1 draft filed;
A5/A6 run sheet filed (`docs/a5-a6-runsheet.md`) with the corrected 28–29 Oct
freeze window and the row-30 pacing arithmetic.*
Unchanged: A5/A6 window (~25–28 Oct) and the freeze-before-session-#31 rule.
