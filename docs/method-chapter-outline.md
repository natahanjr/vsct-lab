# D1 — Method chapter outline

**Status:** working outline (2026-10-18). Drafting spec for the thesis *Method*
chapter (proposal §3), built **only from frozen materials** (pre-registration
v1.0, `analysis-schema.md`, `collection-plan.md`, runbooks, pilot logs). Each
section lists: content to write → sources to verify against → suggested
exhibit. No new decisions are made here; unresolved items sit in *Open items*.

**Story arc (write this once, use everywhere).** Stealthy privilege escalation
hides during low-volume periods: a single global threshold calibrated on the
pooled stream over-alerts on ordinary benign traffic there, so operators raise
it and quiet attacks slip through (detection asymmetry vs volume). The method
answers with (i) a testbed that produces volume regimes *measurably*, with
ground truth independent of the rule engine; (ii) a lightweight, deterministic
feature pipeline (static replication features + per-entity
temporal/behavioral features); (iii) **VSCT** — split-conformal, per-volume-
stratum (Mondrian) thresholds at a ≤ 5 % false-positive ceiling with
small-stratum shrinkage — compared against replication and ablation
conditions on an identical, pre-registered held-out stream.

## 3.1 Research design overview

- Confirmatory, pre-registered, paired experiment: every condition scores the
  *same* test stream (event-level pairing); no test-week data used for
  training/calibration/tuning. Conditions C1–C5 + IsolationForest comparator.
- Unit of analysis: the labeled malicious **event** for FNR; outcome measure:
  relative low-stratum FNR reduction Δ (C4 vs C1) at the matched **aggregate**
  5 % FP budget (per-stratum-matched reading co-reported; §3.10).
- Contribution map: (a) measurement of the volume–FN gap on a controlled
  testbed; (b) VSCT method; (c) temporal/behavioral feature contribution
  (ablation); (d) reproducible, pre-registered evaluation design.
- Sources: pre-reg §1, §4, §8. Exhibit: design diagram (independent variable =
  volume regime; conditions × same stream).

## 3.2 Testbed and instrumentation

- Single workstation host (isolated lab); Wazuh **4.14.9** single-node via
  Docker Compose (manager/indexer/dashboard); archives stream enabled and
  verified inside the container; raw daily exports `data/raw/<date>/` with
  sha256 manifests (`pull-archives.py`).
- Endpoints: 2× Ubuntu 22.04 (`ubuntu-ep-1`, `ubuntu-ep-2`), 1× Windows 11
  Enterprise evaluation (`win-ep-1`); attack-runner VM (fixed lab IP,
  192.168.122.20) holds the "leaked credentials" and runs all playbooks.
- Windows specifics: Defender real-time/behavior/script/IOAV disabled with
  Tamper Protection off, persisted via Group Policy + boot-time keepalive,
  verified before sessions (out-of-scope for detection layer; documented as a
  limitation). Runbook health checks (autologon session, sshd, WazuhSvc).
- Benign load: `benign/loadgen.py`, source mix 70/20/10 (syslog/web/sudo),
  requested vs **measured** rates documented (`benign/README.md`).
- Sources: `README.md`, `00–06` scripts, `compose/lab-overrides/`,
  `vms/win-ep-1-runbook.md`, `benign/README.md`. Exhibit: **topology figure**.

## 3.3 Threat model and attack executions

- Four techniques (stealth profile: single short innocuous commands):
  | ATT&CK | Target | Story | Core observables |
  - T1548.003 sudo abuse (misconfigured NOPASSWD `find` → shell as root);
  - T1548.002 UAC bypass on Windows (scheduled-task medium-integrity context →
    `ms-settings` protocol-handler hijack → `fodhelper.exe` elevation; also
    yields T1053.005 observables);
  - T1068 SUID exploitation (planted vulnerable helper → root shell);
  - T1078 valid accounts (leaked service credentials → discovery burst).
- Ground truth from the orchestrator, never from Wazuh rules: every execution
  stamped (`start_utc`/`end_utc`), `capture_verified` required for inclusion;
  labels schema documented; pilot iterations and their exclusions.
- Why the Windows technique is positioned inside the interactive session
  (SSH sessions are high-integrity/non-interactive → cannot exercise UAC).
- Sources: `attacks/README.md`, `attacks/pilot-log.md`,
  `docs/labels_schema.md`, pre-reg §3. Exhibit: **techniques table**
  (ATT&CK × target × playbook × expected observables).

## 3.4 Collection protocol and volume regimes

- Schedule: 45 sessions over ~3 weeks (weeks 1–2 training incl. calibration
  slice; week 3 = test, scored once). Per technique/regime: ≥ 12 executions
  (repetitions table; 900 s sessions; K=5 per session, K=1 for Windows low —
  the SSH-churn executes would breach the < 2 eps QC gate).
- Driver (`collect.py` + `run-day.sh`, cron 20:30 local, self-pacing
  `ceil(remaining/(21−runs_done))`, single-instance locks, `state.json`);
  session self-QC stratum gate; exclusion/replacement convention; no
  collection-side change at the W2→W3 boundary.
- Strata are **measured, not requested** (trailing 5-min archived-event rate;
  low < 2, moderate 2–50, high ≥ 50 eps) — with the requested→measured
  mapping table and its causes (audit cascade ≈2.7×; Windows ingest ceiling
  ~20–25 eps → Windows covers low+moderate only).
- Sources: `docs/collection-plan.md`, pre-reg §3, `collection/` scripts.
  Exhibits: **requested→measured table**; volume traces (calib2 series).

## 3.5 Ground truth labeling and the corpus

- Event definition (one archived endpoint document); malicious = inside a
  labeled execution window + pre-registered padding (±10–30 s, skew
  absorber); session-level classification priority (pre-collection /
  malicious / excluded_session / benign) and guarded windows for excluded
  sessions.
- Corpus: ≥ 60,000 labeled events = all attack-bearing windows + stratified
  benign samples; imbalance retained (no resampling); exclusions (M3 pilots,
  pre-M4 calibration, pre-approval smokes, rehearsal/QC-fail sessions).
- Labeling-error audit: stratified random ≥ 10 % of executions re-checked
  against raw lines; error rate reported as a limitation.
- Sources: pre-reg §2–3, `analysis/dataset.py`, `labels_schema.md`,
  `labels/collections.jsonl` + `exclusions.jsonl`.

## 3.6 Data pipeline overview (Steps 1–5)

- One architecture paragraph + figure: raw archives → **Step 1** parser
  (canonical events; endpoint-only inclusion; dedupe; reconciliation
  identity `kept+skipped+dup+malformed = raw`; deterministic output hashes) →
  **Step 2** labeled dataset (`dataset.py`: labels, strata, classification,
  accounting) → **Step 3** features (`features.py`: sparse static+temporal;
  vocab) → **Step 4** condition harness (`baseline.py`: session-level splits,
  learners, conformal thresholds) → **Step 5** paired evaluation
  (`evaluate.py`: Δ, exact McNemar, bootstrap CIs).
- Determinism contract: sorted keys, fixed separators, gzip mtime=0,
  byte-identical re-runs; per-day input/output hashes in every report.
- Sources: `docs/analysis-schema.md` (Steps 1–5). Exhibit: **pipeline
  figure**.

## 3.7 Feature sets (Step 3)

- `static.*` (replication-compatible snapshot): rule level/groups/ids,
  decoder/location, user (resolved), audit type, Windows event id, action
  flags (execve/sudo/auth/privileged/…), log length, agent one-hot.
- `temp.*` (temporal/behavioral): per-entity 60 s counts (source/group
  families), EWMA deviation z-scores (volume, gap), bounded behavioral
  sequences (sudo→exec→sensitive-file bucket counts SE/EF/SF/SEF + token
  counts), hour-of-day cyclical encodings.
- Sparse encoding, capped vocabularies (top-N, tie by name, unseen→`other`),
  deterministic emission; feature-space size to be quoted from the A5
  (frozen) vocab.
- Design rationale: lightweight and deterministic (no deep encoders, proposal
  §3.5); temporal context is the mechanism that should survive volume changes.
- Sources: pre-reg §5, schema §Step 3, `analysis/features.py`.

## 3.8 Conditions and learners

- Table C1–C5 + IF: feature set × threshold strategy × purpose (replication;
  calibration effect within RF; temporal effect under global thresholds;
  full framework; learner control isolating feature vs learner change).
- Learner parameters (single source of truth in code, frozen at A6):
  RF 300 trees seed 42; XGBoost 300 rounds, depth 6, lr 0.1, row/col
  subsample 0.8, `hist`; IsolationForest 300 trees seed 42 (fit on benign
  training events, score = −`score_samples`); no resampling.
- Determinism note: RF/IF single-threaded for byte-identical exports; XGB
  `hist` thread-deterministic (verified by re-run; hashes quoted).
- Sources: pre-reg §4–5, schema §Step 4, `analysis/baseline.py`.

## 3.9 VSCT — Volume-Stratified Conformal Thresholding

- Formal procedure (quote mechanism, not code): split conformal on the
  calibration split; per-stratum (Mondrian) thresholds = ⌈(n_s+1)(1−τ_FP)⌉-th
  smallest score; τ_FP = 5 %; strict `>` decision; small-stratum shrink to
  the pooled threshold when n_s < N_min = 2/τ_FP = 40, flagged in reporting.
- **Benign-only calibration** (pre-reg §10 clarification, 2026-10-18): the
  ceiling is a benign-event claim; benign-only quantiles enforce it directly;
  pooled-class calibration exceeds benign τ exactly when the malicious alert
  rate at the threshold is below τ. State it crisply, one paragraph + the
  equivalence.
- Guarantee and assumptions: exchangeability within stratum; distribution-free
  finite-sample coverage; honest discussion; the later test week is the
  temporal holdout perspective; drift-adaptive recalibration = future work.
- Measurement characteristics: tie-block conservatism of strict `>`;
  achieved-FP reporting with binomial CIs.
- Sources: pre-reg §6 + §10, schema §Step 4. Exhibit: **VSCT schematic**
  (score distributions by stratum; global vs per-stratum thresholds).

## 3.10 Evaluation design and statistics (Step 5)

- Splits: session-level, disjoint; calibration slice reserved first (rule
  sized ≥ 40 low-stratum points; exact rule frozen at A6), then test, then
  training = all remaining included sessions; scoring once after freeze.
- Primary endpoint: Δ = 1 − FNR_C4(low)/FNR_C1(low); decision constants
  (success Δ ≥ 50 % & p < 0.05; partial 25–50 % & p < 0.05); one-sided exact
  McNemar on discordant pairs; 95 % event-level bootstrap CI (B = 2,000,
  seed 42); matched **aggregate** 5 % budget (per-stratum-matched reading
  co-reported), no post-hoc threshold tuning.
- Secondaries (descriptive): per-technique, high stratum, coverage vs ceiling,
  precision/recall/F1/PR-AUC, alert-volume reduction; multiplicity statement
  (one primary endpoint; secondaries not alpha-spending).
- Power analysis summary (Appendix A: N ≈ 90–440 low-volume malicious events
  for 80 % power at Δ = 50 %, depending on baseline FNR; sizing rationale).
- Pairing mechanics: doc_id-verified positional alignment (fallback: doc_id
  join); mismatches abort/counted.
- Sources: pre-reg §7–8 + Appendix A, schema §Step 5, `evaluate.py`.

## 3.11 Reproducibility and integrity mechanisms

- Pre-registration + hash chain: v1.0 hash; §10 append-only deviations log;
  append hashes recorded in `docs/pre-registration.sha256`.
- Analysis code freeze before the test week (`docs/analysis-code.sha256`:
  code + requirements + vocab + calibration-rule string + learner params);
  no code changes after; any → §10 + exploratory.
- Pinned environment (`requirements.txt`; exact versions); byte-identical
  score exports (determinism audit); trained-never-sees-test guarantee;
  scored-once policy; dev artifacts are harness checks, never results.
- Sources: this file's siblings + PLAN.md log.

## 3.12 Implementation reference

- Module table: `parser.py` (Step 1), `dataset.py` (Step 2), `features.py`
  (Step 3), `baseline.py` (Step 4), `evaluate.py` (Step 5), collection
  (`collect.py`, `run-day.sh`, `pull-archives.py`, `verify-day.py`),
  labeling (`orchestrate.py`, `mark-verified.py`, `sync-labels.sh`),
  load generation (`benign/loadgen.py`), Windows tooling (`vms/`).
- Language/runtime: Python 3.12 (stdlib Steps 1–3; pinned venv Steps 4–5).
- Exhibit: **module inventory table** (role × step × frozen-at).

## 3.13 Limitations defined by the method (feeds D2)

- Dual-ingest duplicate documents (kept per unit definition; sensitivity flag
  secondary only); Windows ingest ceiling; measured-strata ramps and the
  Windows self-elevation of its own churn; tie-block conservatism; Defender
  disabled (lab control); exchangeability assumption; idle-benign scope
  (in-session generalization); labeling-error rate; single-workstation scale;
  K=1 Windows low sessions; no deep sequence models (scope).
- Sources: schema "Data notes", pre-reg §3, tracker D2 list.

## Exhibit inventory (checklist)

1. Fig — testbed topology. 2. Fig — data pipeline (Steps 1–5). 3. Fig —
volume traces (requested vs measured; stratum ramps). 4. Fig — VSCT schematic.
5. Tab — techniques × observables. 6. Tab — requested→measured mapping.
7. Tab — conditions C1–C5 + IF. 8. Tab — endpoints/decision rule. 9. Tab —
module inventory.

## Open items before drafting (verify at A5/A6)

- Calibration-slice rule: exact `--calib-rule` string + coverage per stratum
  (A6 checklist item 1).
- Official run recipe (commands/tags) → quote in 3.10 AND in
  `docs/analysis-code.sha256` record.
- Feature-space size/keys: quote the A5 frozen vocab, not dev numbers.
- Appendix A statement: update with observed per-session label counts
  (collections.jsonl) **before** the test week (pre-reg Appendix A promise).
- Final corpus counts for §3.5 text (after week 2 closes).
- Keep all dev-slice mechanics numbers **out** of the method chapter (they are
  harness checks; results chapter covers only the frozen run).
