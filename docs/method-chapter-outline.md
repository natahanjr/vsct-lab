# D1 — Method chapter outline

**Status:** re-based **2026-10-30** on the authoritative final proposal PDF
(26 Oct 2026). Drafting spec for the thesis *Method* chapter (proposal §3),
built **only from frozen materials** (pre-registration v1.0 + §10 entries
1–8, `analysis-schema.md`, `collection-plan.md`, runbooks, pilot logs). Each
section lists: content to write → sources to verify against → suggested
exhibit. The confirmatory scope is **Linux only, C1–C2 (RF static), C2 vs
C1 primary, rule-surfaced ML-layer FNR**; C3–C5/IF, temporal features and
Windows are exploratory/optional. Unresolved items sit in *Open items*.

**Story arc (write this once, use everywhere).** Stealthy privilege escalation
hides during low-volume periods: a single global threshold calibrated on the
pooled stream over-alerts on ordinary benign traffic there, so operators raise
it and quiet attacks slip through (detection asymmetry vs volume). The method
answers with (i) a testbed that produces volume regimes *measurably*, with
ground truth independent of the rule engine; (ii) a lightweight, deterministic
**static** feature pipeline (the temporal/behavioural set is an optional
extension); (iii) **VSCT** — split-conformal, per-volume-stratum (Mondrian)
thresholds at a ≤ 5 % false-positive ceiling with small-stratum shrinkage —
compared against the global-threshold replication (C1) on an identical,
pre-registered held-out stream. The confirmatory contrast is **C2 vs C1**;
C3–C5/IF are exploratory/optional.

## 3.1 Research design overview

- Confirmatory, pre-registered, paired experiment: every condition scores the
  *same* test stream (event-level pairing); no test-week data used for
  training/calibration/tuning. Confirmatory conditions **C1 (RF static +
  global)** and **C2 (RF static + VSCT)**; C3–C5 + IsolationForest are
  exploratory/optional.
- Unit of analysis: the labelled malicious **event** for FNR; primary
  population = **rule-surfaced** malicious events (`rule_level > 0`);
  outcome measure: relative low-stratum ML-layer FNR reduction **Δ (C2 vs
  C1)** at the matched **aggregate** 5 % FP budget (per-stratum-matched
  reading co-reported; §3.10). The all-event/end-to-end rate is a mandatory
  secondary.
- Contribution map: (a) measurement of the volume–FN gap on a controlled
  Linux testbed; (b) VSCT method; (c) optional temporal/behavioural
  extension (exploratory); (d) reproducible, pre-registered evaluation
  design.
- Sources: pre-reg §1, §4, §8. Exhibit: design diagram (independent variable =
  volume regime; conditions × same stream).

## 3.2 Testbed and instrumentation

- Single workstation host (isolated lab); Wazuh **4.14.9** single-node via
  Docker Compose (manager/indexer/dashboard); archives stream enabled and
  verified inside the container; raw daily exports `data/raw/<date>/` with
  sha256 manifests (`pull-archives.py`).
- Confirmatory endpoints: 2× Ubuntu 22.04 (`ubuntu-ep-1`, `ubuntu-ep-2`);
  attack-runner VM (fixed lab IP, 192.168.122.20) holds the "leaked
  credentials" and runs all playbooks. **Windows (`win-ep-1`) is out of
  scope** in the final proposal; any Windows material is exploratory only
  and is not part of the confirmatory corpus.
- The Linux endpoints use auditd/syslog/auth/sudo telemetry through Wazuh
  agents; the runner and endpoint health checks are documented in the
  runbooks.
- Benign load: `benign/loadgen.py`, source mix 70/20/10 (syslog/web/sudo),
  requested vs **measured** rates documented (`benign/README.md`).
- Sources: `README.md`, `00–06` scripts, `compose/lab-overrides/`,
  `vms/win-ep-1-runbook.md`, `benign/README.md`. Exhibit: **topology figure**.

## 3.3 Threat model and attack executions

- Three confirmatory Linux techniques (stealth profile: single short
  innocuous commands):
  | ATT&CK | Target | Story | Core observables |
  - T1548.003 sudo abuse (misconfigured NOPASSWD `find` → shell as root);
  - T1068 SUID exploitation (planted vulnerable helper → root shell);
  - T1078 valid accounts (leaked service credentials → discovery burst).
- The Windows UAC-bypass technique (T1548.002) was collected in weeks 1–2
  but is **out of confirmatory scope** under the final proposal; it is
  retained only as exploratory material. The confirmatory design is the
  3 Linux techniques × 3 volume regimes = 9 cells.
- Ground truth from the orchestrator, never from Wazuh rules: every execution
  stamped (`start_utc`/`end_utc`), `capture_verified` required for inclusion;
  labels schema documented; pilot iterations and their exclusions.
- Sources: `attacks/README.md`, `attacks/pilot-log.md`,
  `docs/labels_schema.md`, pre-reg §3. Exhibit: **techniques table**
  (ATT&CK × target × playbook × expected observables).

## 3.4 Collection protocol and volume regimes

- Confirmatory schedule: **27 Linux sessions over ~3 weeks** (weeks 1–2
  training incl. calibration slice; week 3 = test, scored once), **9
  technique–regime cells × 15 executions**. Per cell: 3 sessions × 5
  executions (900 s sessions); test week: 5 executions per cell. The
  all-data 45-session plan included Windows rows, which are now out of
  confirmatory scope.
- Driver (`collect.py` + `run-day.sh`, cron 20:30 local, self-pacing
  `ceil(remaining/(21−runs_done))`, single-instance locks, `state.json`);
  session self-QC stratum gate; exclusion/replacement convention; no
  collection-side change at the W2→W3 boundary.
- Strata are **measured, not requested** (trailing 5-min archived-event rate;
  low < 2, moderate 2–50, high ≥ 50 eps) — with the requested→measured
  mapping table and its causes (audit cascade ≈2.7×). All 9 Linux cells have
  low, moderate and high coverage; Windows is out of confirmatory scope.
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
- Primary endpoint: **Δ = 1 − FNR_C2(low)/FNR_C1(low)** on the **rule-surfaced
  ML-layer** population (`rule_level > 0`); decision constants (success
  Δ ≥ 50 % & p < 0.05; partial 25–50 % & p < 0.05); one-sided exact McNemar
  on discordant pairs; 95 % event-level bootstrap CI (B = 2,000, seed 42);
  matched **aggregate** 5 % budget (per-stratum-matched reading co-reported),
  no post-hoc threshold tuning. C4 vs C1 is the optional temporal extension.
- Secondaries (descriptive): all-event/end-to-end FNR at event and execution
  level, execution-level paired test + execution-clustered CI, per-technique,
  high stratum, coverage vs ceiling, precision/recall/F1/PR-AUC (all-event and
  rule-surfaced), alert-volume reduction; multiplicity statement (one primary
  endpoint; secondaries not alpha-spending).
- Power analysis summary (Appendix A: N ≈ 90–440 low-volume malicious events
  for 80 % power at Δ = 50 %, depending on baseline FNR; weeks-1–2 Linux-only
  low-volume counts are 3,859 all-event / 151 rule-surfaced, and the observed
  baseline rule-surfaced FNR is high, so the test remains adequately powered;
  report the exact test-week N and achieved power).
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
  load generation (`benign/loadgen.py`), Windows tooling (`vms/`, optional
  and out of confirmatory scope).
- Language/runtime: Python 3.12 (stdlib Steps 1–3; pinned venv Steps 4–5).
- Exhibit: **module inventory table** (role × step × frozen-at).

## 3.13 Limitations defined by the method (feeds D2)

- Dual-ingest duplicate documents (kept per unit definition; sensitivity flag
  secondary only); measured-strata ramps; tie-block conservatism;
  exchangeability assumption; idle-benign scope (in-session generalization);
  labeling-error rate; single-workstation scale; no deep sequence models
  (scope). Windows telemetry, the Windows ingest ceiling and the K=1 Windows
  low sessions are **out of confirmatory scope** and appear only as
  exploratory notes.
- Sources: schema "Data notes", pre-reg §3, tracker D2 list.

## Exhibit inventory (checklist)

1. Fig — testbed topology. 2. Fig — data pipeline (Steps 1–5). 3. Fig —
volume traces (requested vs measured; stratum ramps). 4. Fig — VSCT schematic.
5. Tab — techniques × observables. 6. Tab — requested→measured mapping.
7. Tab — confirmatory conditions C1–C2, with C3–C5 + IF in an exploratory
appendix. 8. Tab — endpoints/decision rule (C2 vs C1 primary, rule-surfaced
ML-layer). 9. Tab — module inventory.

## Open items before drafting (verify at A6 / scoring)

- Calibration-slice rule: **Linux-only A5 IDs** (9 sessions: 3 low, 3
  moderate, 3 high), not a re-applied `last-per-cell` rule (which now pulls
  test-week low sessions into calibration). Quote the exact `--calib-rule
  ids:...` string and the `calib_check --linux-only` coverage.
- Official Linux-only run recipe (commands/tags) → quote in 3.10 AND in
  `docs/analysis-code.sha256` record.
- Feature-space size/keys: quote the A5 frozen vocab (189 keys), not dev
  numbers.
- Appendix A statement: observed weeks-1–2 Linux-only low-volume counts are
  3,859 all-event / 151 rule-surfaced; update with the final test-week counts
  before scoring (pre-reg Appendix A promise).
- Final corpus counts for §3.5 text (Linux-only; after the test week closes).
- Keep all dev-slice mechanics numbers **out** of the method chapter (they are
  harness checks; results chapter covers only the frozen run).
