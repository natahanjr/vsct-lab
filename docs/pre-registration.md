# VSCT — Pre-registration of the confirmatory evaluation

**Status: APPROVED v1.0 — frozen 2026-10-18 (supervisor-approved as-is).**
Per the proposal (§3.8), the analysis plan (metrics, thresholds, strata, unit of
analysis, power analysis, decision rule) is pre-registered as a written,
supervisor-approved protocol **before the final test week begins**. This file is
the frozen text of that protocol. The SHA-256 of this document is recorded in
`docs/pre-registration.sha256` (and in `PLAN.md`); any post-freeze change is
logged in §10 and, if it touches the primary endpoint, reported as exploratory
only.

- Candidate: Zekarias Nigusu · Ethiopian Defense University (College of Engineering)
- Supervisor: [name withheld]
- Prepared: 2026-10-17 · Approved: 2026-10-18 · Frozen: 2026-10-18
- SHA-256 (of this file): recorded in `docs/pre-registration.sha256`

---

## 1. Purpose and scope

Confirmatory test of whether the proposed framework — temporal/behavioral
features + **Volume-Stratified Conformal Thresholding (VSCT)** (condition C4)
reduces privilege-escalation false negatives in the **low-volume** stratum at a
matched false-positive budget of 5%, compared with the replicated baseline (C1)
and the ablation conditions (C2, C3, C5), on an identical held-out event stream.

Testbed: isolated single-workstation SOC lab (Wazuh 4.14.9 single-node; 2× Ubuntu
22.04 endpoints + 1× Windows 11 Enterprise evaluation endpoint; attack-runner VM
with password-authenticated playbooks). All regimes are produced by controlled
benign load generators; ground-truth labels come from the orchestrator, never
from Wazuh's own rules (avoids bias toward the rule engine's blind spots).

**Endpoint-AV lab control.** The detection layer under test is Wazuh; endpoint
anti-malware auto-remediation is out of scope and would censor attack execution
(Windows Defender's behavior engine removes both the hijack-write process and the
elevated payload — observed and documented, `attacks/pilot-log.md`). Windows
Defender real-time/behavior/script/IOAV protection is therefore **disabled** on
the Windows endpoint for the duration of collection (Tamper Protection off +
`Set-MpPreference` controls made persistent via Group Policy registry keys; state
is enforced by a boot-time keepalive task and verified before sessions;
`vms/win-defender-disable.ps1`, `vms/win-ep-1-runbook.md`). Linux endpoints have
no endpoint AV installed. This configuration is fixed before collection and
reported in the thesis limitations.

The confirmatory test week is the **final week** of collection (proposal §3.4
ordering). No data from the test week is used for training, calibration, feature
tuning, or threshold selection.

## 2. Operational definitions

- **Event**: one archived telemetry document (Wazuh `wazuh-archives-*`) from a
  lab endpoint.
- **Volume regime** (per endpoint, measured, not requested): computed from
  archived events as a trailing 5-minute rate.
  - **low**: < 2 events/s · **moderate**: 2–50 · **high**: ≥ 50.
  - Primary contrast: low vs high (proposal §1.3).
- **Malicious event**: an event within a labeled execution window (see §3),
  which includes the pre-registered padding (±10–30 s) to absorb
  action-vs-ingest timestamp skew.
- **False negative (FN)**: a malicious event not surfaced as an alert.
  Two quantities are distinguished and reported separately:
  1. **ML-layer FNR (primary)**: among malicious events that the pipeline's
     scoring stage *observes*, the fraction scored below the decision threshold
     (i.e., not elevated to an alert by the ML layer).
  2. **End-to-end FNR (secondary)**: among all labeled malicious events, the
     fraction with no alert produced anywhere in the pipeline (including
     Wazuh rule-engine misses).
- **Unit of analysis**: the labeled malicious *event* for FNR; entity-window
  (per host/user, 60 s) for the feature tensor.
- Web/user-facing hosts may have multiple labels per execution; each execution
  contributes all of its events.

## 3. Data collection protocol (as executed)

- **Techniques** (4): T1548.003 (sudo abuse), T1548.002 (UAC bypass, Windows),
  T1068 (SUID/exploit), T1078 (valid accounts).
- **T1548.002 execution context (fixed implementation).** SSH administrator
  sessions on Windows are high-integrity (no UAC filtering) and run on a
  non-interactive window station, so they cannot exercise the UAC boundary; the
  technique is therefore positioned where userland malware runs — inside the
  logged-on user's **medium-integrity interactive session** — via a scheduled
  task created by the (labadmin) attacker for itself (interactive token; this
  also yields genuine T1053.005 observables). The agent then hijacks the
  `ms-settings` protocol handler (`HKCU\...\ms-settings\Shell\Open\command` +
  empty `DelegateExecute`) and triggers the still-auto-elevating `fodhelper.exe`
  to obtain a high-integrity payload (verified in pilot r3; see
  `attacks/pilot-log.md`).
- **Repetitions**: ≥ 12 executions per technique per regime (proposal §1.3.2).
  Per-endpoint regime scope: T1548.003 / T1068 / T1078 (Linux) run all three
  strata; T1548.002 (Windows) runs low + moderate only — the Windows endpoint's
  agent ingest saturates at ~20-25 archived events/s, so a high stratum there
  would be ingestion-limited, not workload-driven (mapping note below).
  Sessions are driven by `collect.py`: one endpoint × one regime × K attacks at
  randomized offsets (≥ 90 s apart, ≥ 60 s from window edges); noisy sessions
  that fail the stratum self-QC are excluded and repeated. `collect.py` refuses
  win+high outright.
- **Requested → measured volume mapping** (final series, 2026-10-17, targeted
  audit policy; archived in `benign/README.md`):
  | requested | measured | note |
  |---|---|---|
  | 0.5 eps (low) | **1.35 eps** | includes session/sudo audit cascade (≈2.7×) |
  | 0.35 eps (low, no-sudo control) | **0.34 eps** | 1:1 mapping — proves the multiplier is the audit cascade |
  | 10 eps (medium) | **23.50 eps** | |
  | 60 eps (high) | **136.11 eps** | |
  | win 0.5 eps (low) | **1.05 eps** | Windows: ~2 archived docs per emission (process + conhost) |
  | win 8 eps (moderate) | **15.49 eps** | sustained 1:1 (5003 ≈ 4972 generated + baseline) |
  The Windows endpoint produces **low and moderate strata only**: above
  ~20–25 archived events/s its agent's eventchannel ingest saturates (it lags,
  never loses; a 60-s probe at ~42 events/s generation settled fully within
  ~5 min). Ceiling evidence: `benign/README.md` (series `calib2`).
  Consequently T1548.002 covers low + moderate; high-stratum characterization
  rests on the Linux techniques. Sessions run the standard 900-s duration on all
  endpoints (fixed per-session orchestration churn amortizes over the window; a
  300-s geometry understates the low-stratum QC margin on Windows).
  Sessions record their own measured eps (QC) in `labels/collections.jsonl`.
- **Ground truth**: orchestrator labels per execution (`docs/labels_schema.md`),
  with `capture_verified: true` required for inclusion in the corpus.
  Verification queries against the archives use `match_phrase` on `full_log`
  plus padded windows.
- **Labeling error**: a stratified random sample of ≥ 10 % of executions is
  manually re-checked against raw log lines; the estimated labeling error rate
  is reported as a limitation.
- **Corpus**: ≥ 60,000 labeled events = all attack-bearing windows plus
  stratified benign samples matched by volume regime (imbalance retained, not
  resampled).
- **Excluded data** (never in the confirmatory corpus): M3 pilot executions
  (9 runs: 6 Linux + 3 Windows iterations; policy/chain-verification purposes),
  all pre-M4 calibration series, and all pre-approval smoke/pilot sessions
  (incl. the 2026-10-17 pipeline smokes on win-ep-1).

## 4. Experimental conditions (C1–C5, proposal Table 3.1)

| Condition | Feature set | Threshold strategy | Purpose |
|---|---|---|---|
| C1 (baseline) | Static snapshot features | Global threshold | Replication of prior work (Random Forest; Chamkar et al., 2025) |
| C2 | Static snapshot features | Volume-stratified conformal | Calibration effect within the replication learner (C2 vs C1) |
| C3 | Temporal/behavioral features | Global threshold | Temporal-feature effect under global thresholds (C3 vs C5) |
| C4 (proposed) | Temporal/behavioral features | Volume-stratified conformal | Full framework (vs C3 for calibration; vs C1 jointly) |
| C5 | Static snapshot features | Global threshold (XGBoost) | Learner control: isolates the feature-set change from the learner change (C5 vs C3) |

An Isolation Forest comparator (unsupervised, static features) is included as in
the baseline study. Deep sequence models are explicitly out of scope.

## 5. Features and learners

- **Static snapshot features** (per event, replication-compatible): rule level
  and groups, decoder/source, log source, user/entity identifiers, event action
  fields — final list frozen in the pipeline code at approval.
- **Temporal/behavioral features** (per entity 60 s window): event counts by
  source and rule group; deviation scores (z-scores) against an EWMA baseline;
  short behavioral sequences (e.g., sudo → exec → sensitive-file access) with
  bounded lags, encoded as small pattern-frequency features. The lightweight
  design keeps the deterministic timeline (proposal §3.5); no deep encoders.
- **Learners**: Random Forest (C1; also C2), XGBoost (C3–C5), Isolation Forest
  comparator. Hyperparameters frozen at approval; identical partitions for all
  conditions.

## 6. VSCT procedure (formal)

Inputs: detector scores on a calibration set disjoint from training and test
data; exhaustive volume strata (low < 2, moderate 2–50, high ≥ 50 eps);
false-positive ceiling τ_FP = 5 %.

1. Train the learner on the training split (§7).
2. On the calibration split, compute nonconformity scores for all events.
3. **Per-stratum thresholds**: for stratum s with n_s calibration points,
   threshold t_s = the ⌈(n_s + 1)(1 − τ_FP)⌉-th smallest score in s (split
   conformal; Mondrian stratification).
4. **Small-stratum handling**: if n_s < N_min = 2/τ_FP = 40, shrink t_s toward
   the pooled (global) conformal threshold and flag the stratum in reporting.
5. **Decision**: an event is alerted iff its score > threshold of its stratum.
6. **Claimed property**: under exchangeability within stratum, per-stratum
   false-positive rate ≤ τ_FP with distribution-free confidence 1 − α
   (Angelopoulos & Bates, 2023); false negatives are minimized subject to this
   ceiling (asymmetric error control, Angelopoulos et al., 2024). Empirical
   per-stratum coverage is reported with binomial CIs. Exchangeability is
   discussed honestly as an assumption, with a temporal (later-period) holdout
   as the robustness check; online drift-adaptive recalibration is future work.

## 7. Splits and freezing

- **Training**: collection weeks 1–2 (sessions), excluding the calibration slice.
- **Calibration**: a stratified slice disjoint from the training data
  (sampling rule sized to guarantee ≥ 40 low-stratum points; exact rule frozen
  before the test week).
- **Test**: the final collection week, all sessions; the stream is scored
  **once** after freezing. Threshold selection for every condition — including
  all global-threshold baselines — is performed exclusively on the calibration
  split.
- **Freezing**: analysis code (feature extraction, training, calibration,
  scoring, statistics) is frozen and hashed at approval; any post-freeze change
  is logged in §10 and, if it touches the primary endpoint, reported as
  exploratory only.

## 8. Endpoints, decision rule, statistics

- **Primary endpoint**: relative reduction in the **low-volume ML-layer FNR**
  (aggregate over techniques), C4 vs C1, at the matched 5 % aggregate
  false-positive budget:
  Δ = 1 − FNR_C4(low) / FNR_C1(low).
- **Decision rule** (all conditions score the identical test stream; paired
  event-level FN status):
  - **Success**: Δ ≥ 50 % AND one-sided McNemar / permutation test p < 0.05.
  - **Partial**: 25 % ≤ Δ < 50 % AND p < 0.05 — reported as partial with the
    shortfall quantified. (*)
  - **Not achieved**: p ≥ 0.05 or Δ < 25 %. (*)
  - (*) Boundary values confirmed with the supervisor at approval; they are not
    adjustable after the test week begins.
- **Secondary**: per-technique reductions (T1548.x, T1068, T1078); high-volume
  effect (characterized, not assumed); per-stratum empirical coverage and
  deviation from the 5 % ceiling; precision, recall, F1, PR-AUC; alert-volume
  reduction vs rule-based Wazuh; 95 % bootstrap CIs.
- **Operational**: end-to-end per-event latency p95 < 100 ms; sustained
  throughput ≥ 500 events/s on the reference machine (proposal §3.1 acceptance).
- **Multiplicity**: one primary endpoint; secondaries are descriptive with
  CIs and are not used for alpha spending. A prospective power analysis is
  attached at approval (executions per technique/regime drive the design).

## 9. Integrity notes

- Paired within-experiment FN measurement: every condition is evaluated on the
  same labeled test stream, so comparisons are paired at the event level.
- The test week is collected with the same tooling as all other weeks; no
  collection-side change is made at the boundary.
- Model training never sees test-week data; the test week is scored once.

## 10. Deviations log (append-only)

| Date | Deviation | Rationale | Impact |
|---|---|---|---|
| 2026-10-18 | **Clarification (pre-test-week), not an endpoint change:** §6 step 2's "nonconformity scores for all events" is implemented as scores for the calibration split's *benign* events only | §6 step 6's ≤ τ_FP ceiling is a statement about benign events; split-conformal quantiles of the benign calibration scores enforce it directly and distribution-free. With pooled-class calibration (benign + malicious scores), the per-stratum benign FP rate exceeds τ exactly when the malicious alert rate at the threshold is below τ — the low-detection regime this study targets. Decided from the stated property alone; no outcome data from any week used (test week not started as of this entry) | None on procedure or endpoints. Thresholds = ⌈(n_s+1)(1−τ_FP)⌉-th smallest *benign* score in stratum s (`analysis/baseline.py`; contract in `docs/analysis-schema.md` §Step 4). This append changes the file hash — the v1.0 approved hash remains recorded in `docs/pre-registration.sha256`, with this append's hash recorded alongside |
| 2026-10-20 | **Clarification (pre-test-week) of the false-positive budget the primary endpoint is read at.** §8 fixes Δ = 1 − FNR_C4(low)/FNR_C1(low) "at the matched 5 % aggregate false-positive budget" but does not state the operating point each arm is held to. As implemented, the two arms were constrained **asymmetrically**: VSCT's per-stratum conformal construction enforces the ≤ τ_FP ceiling *in every stratum by construction* (§6 step 3), whereas the global-threshold baseline is constrained only in aggregate and may place its entire error budget in a single stratum. Measured on the week-1 dev corpus, the global threshold reached a **49.9 %** benign FP rate in the low stratum at the 5 % aggregate budget (and 1.05 % in the moderate stratum), so the §8 comparison as implemented measured *error-budget allocation* rather than *detection capability* and produced a large negative Δ for the treatment. **Amendment:** the pre-registered primary endpoint is **unchanged** — it continues to read Δ at the aggregate 5 % budget, which is the policy stated in the proposal (§3.8) and the comparison the pre-registration froze. A **per-stratum-matched reading is added as a mandatory co-reported secondary**: the global-threshold baseline is re-derived at the single global threshold that honours the per-stratum ceiling in every stratum (max over strata of the §6 conformal thresholds, computed from the **calibration split's benign events only**, so no test-stream tuning is introduced), which places both arms under the same per-stratum FP guarantee. Both readings are computed and reported for every condition by `analysis/evaluate.py --budget {aggregate|matched}` (default `aggregate`, the pre-registered reading), together with the **achieved per-stratum false-positive rate of every condition under both readings**. The per-stratum allocation profile is therefore a first-class reported result: the global-threshold baseline reaches the aggregate 5 % budget by placing ≈ 50 % of its error budget in the low-volume stratum and ≈ 1 % in the moderate stratum, which is the alert-fatigue pattern this study targets, whereas the stratified method holds every stratum at the ceiling. | The named method's claim is a *per-stratum* guarantee (§6 step 6, H2); holding the baseline to the same guarantee is the like-for-like comparison of the two thresholding strategies, while the aggregate reading answers the separate operational question of how each method spends a shared budget. Decided from the arms' construction and the week-1 dev mechanics; **no test-week data existed when this was written** (test week = rows 31–45, from 2026-10-29) and the confirmatory test stream had not been collected, scored or examined | The decision rule (Δ ≥ 50 % AND one-sided exact McNemar p < 0.05) and α = 0.05 are **unchanged**, and the primary endpoint is **not** re-specified: the matched reading is an additional, pre-specified secondary that is computed and reported for every condition alongside the primary, with the achieved per-stratum FP rates, so that the difference between the two readings is visible and quantified rather than hidden, and so that the per-stratum allocation finding is reported as a first-class result. The two readings answer different questions and may disagree in sign; the thesis reports both. Implementation: `analysis/evaluate.py` (`per_stratum_compliant_threshold`), report keys `primary`, `by_stratum` (aggregate, pre-registered), `by_stratum_matched_budget` (secondary), `budget_matched_operating_point` and `fp` (per-stratum coverage for every condition under both readings) |
| 2026-10-20 | **Analysis-code change (pre-test-week, pre-freeze): feature set step3-v1 → step3-v2.** The continuous hour-of-day features `temp.hour_sin` / `temp.hour_cos` are **removed** and replaced by a coarse 4-level UTC day-part categorical `temp.daypart` (night / morning / afternoon / evening) | Every collection session occupies a narrow, non-overlapping time window, so a *continuous* hour-of-day value resolves the **session** rather than the behaviour: a tree ensemble can split the continuous arc at arbitrary precision and separate the training sessions perfectly while carrying no information to unseen sessions. A session-grouped screen on the week-1 dev corpus measured: `static.*` + `temp.hour_*` alone → train FNR **0.0000**, held-out FNR 0.8836 (gap **+0.88**); `static.*` only → train 0.7943, held-out 0.8827 (gap +0.09); `static.*` + all other behavioural groups → train 0.7460, held-out **0.8384**. The feature therefore bought perfect training fit and *zero* transfer, and it masked the genuine held-out benefit of the behavioural features. A coarse day-part keeps the legitimate time-of-day context (night vs business hours) and cannot resolve a single session. Decided from the week-1 **training/calibration** corpus mechanics; **no test-week data was used** and none existed | Feature space 154 → 156 keys (`analysis/features.py`, `FEATURES_VERSION = "step3-v2"`). Pre-freeze, so the code freeze (A6) hashes the corrected feature space. The change is a **strengthening of the analysis**, not a relaxation of a criterion: it removes a source of optimistic training fit and exposes the behavioural features' true held-out contribution. Recorded for the thesis deviation table (D1) and the limitations inventory (D2) |
| 2026-10-20 | **Added (pre-test-week): session-grouped feature admission screen, and four §8 secondaries.** (i) `analysis/feature_admission.py` — every candidate feature group is screened by a **session-grouped** protocol (K folds partitioned by session); a group is admitted only if it improves **held-out** FNR, and the tool exits non-zero if a rejected group is still active in the feature set. (ii) §8's secondary list is extended with the thesis §3.8 / Table 3.2 items: execution-level Δ with an **execution-clustered** bootstrap CI; **end-to-end vs ML-layer** false negatives including rule-stage misses; **alert-volume reduction** vs rule-based Wazuh; and per-stratum coverage of the budget-matched operating point | (i) The pipeline had **no check** for session-fingerprint features — the step3-v1 hour-of-day defect (previous row) went undetected because no session-grouped validation existed. The screen is the guard, and it is a reportable methodological contribution in its own right. (ii) These are the §8 secondaries named in the proposal; the score exports now carry `exec_id` and `rule_level` so they are computable. The **primary** endpoint's unit of analysis remains the **event-level** exact McNemar frozen in v1.0 (supervisor-approved); the thesis §3.8 text additionally asks for execution-level testing with cluster-robust CIs, and that is now supplied as a **secondary** — this entry reconciles the two documents without changing the primary test | Primary endpoint and decision rule unchanged. New report keys: `execution_level`, `cluster_robust_primary`, `end_to_end`, `alert_volume`, `budget_matched_operating_point`. Score exports gain two fields (`exec_id`, `rule_level`) — additive, no change to score, threshold or decision semantics. Thesis §3.8 / Table 3.2 are updated to match (execution-level + cluster-robust stated as the **secondary** lens, event-level exact McNemar as primary) |
| 2026-10-21 | **F1 closure (pre-test-week): normative definitions of the §8 secondaries frozen as Appendix B; delegated-authority record.** Entry 4 named the secondaries and their report keys; this entry fixes their normative definitions: (i) execution-level detection — window `[t0 − 10 s, t1 + 30 s]`, paired by `exec_id`, one-sided exact McNemar (α = 0.05), 95 % percentile session-cluster bootstrap (10,000 replicates, seed 20261020); (ii) end-to-end rule-stage FNR — a rule alert is any event with `rule_id` present (`rule_level` recorded; sensitivity at ≥ 3), reported rule-only and rule-or-ML at event and execution level; (iii) alert volume — ML alerts at each condition's matched 5 % benign-FP threshold and rule alerts; counts/rates, per-session medians/IQR, ratios with session-cluster bootstrap CIs, descriptive; (iv) per-stratum coverage of the budget-matched operating point. Appendix B is normative; the implementation (`analysis/evaluate.py`) is frozen at A6 | The definitions were implemented and exercised on the weeks-1–2 development corpus; fixing the normative text before the test week removes post-hoc definitional latitude. The primary endpoint, decision rule and thresholds are unchanged (entries 2–4). No test-week outcome data existed when this entry was written (test week starts 2026-10-28). The supervisor is unreachable until November 2026; per the candidate's report (2026-10-21) he delegated the pre-freeze decisions ("do by yourself"). Entries 2–5 are therefore recorded under **delegated authority with countersignature pending — no supervisor signature is claimed** | Secondaries remain descriptive, no alpha spending, and cannot reclassify the primary verdict. Appendix B and the implementation hash are included in the A6 freeze manifest |
| 2026-10-24 | **Analysis-code addition (pre-test-week, pre-freeze): FPBC allocation profile emitted by the evaluator.** Inside every `fp` condition entry, `analysis/evaluate.py` now reports an `allocation` block: the achieved per-stratum benign false-positive counts, the allocation shares `a_s = FP_s / Σ_j FP_j`, the concentration ratio `C = max_s (FPR_s / τ_FP)` with `τ_FP = 5 %`, the worst stratum, and the definition string | Thesis §3.8 names the allocation summary (`a_s`, `C`) as a first-class result, and entry 2 already records "the per-stratum allocation profile" as a first-class reported result; emitting it from the evaluator removes arithmetic discretion at reporting time. A recursive diff against the 2026-10-20 `fixv2` development report shows the addition is strictly additive: only the three new `allocation` keys and run metadata (timestamp, runtime) differ; the primary (Δ = −0.4688, b = 3, c = 78) reproduces exactly. Decided from the weeks-1–2 development mechanics already recorded in entry 2; no test-week data existed or was used (test week starts 2026-10-28) | None on procedure, endpoints, thresholds, decision rule or readings — new JSON keys only (`fp[<cond>]["allocation"]`; schema in `docs/analysis-schema.md` Step 5). Pre-freeze, so the A6 freeze manifest hashes the updated `analysis/evaluate.py`. Recorded under the delegated authority of entries 2–5: countersignature pending — no supervisor signature is claimed |
| 2026-10-27 | **Analysis-code change (pre-test-week, pre-freeze): feature `temp.daypart` removed (step3-v2 → step3-v3).** The 4-level UTC day-part feature (`temp.daypart`) is **removed** from the feature set | The feature-admission screen (`analysis/feature_admission.py`, entry 4) ran on the full weeks 1–2 corpus (rows 1–30). `temp.daypart` was **NEUTRAL** (held-out FNR Δ = −0.0019) and the only two UTC-night sessions in the corpus (rows 26, 27) are **both attack sessions**, making the feature label-correlated in training. Removing it eliminates the label correlation and the empty high-stratum calibration slice (`calib_check` now PASS: high = 269,473 benign points, was 0). Decided from the full corpus mechanics; **no test-week data used** | Feature space 189 keys (was 191 with `daypart`); `analysis/features.py` updated, vocab rebuilt from full weeks 1–2 corpus. Pre-freeze, so A6 hashes the corrected feature set. `calib_check --calib-rule last-per-cell` now **PASS** (all strata ≥ 40 benign points). This is a **strengthening**: removes a label-correlated feature and restores the calibration guarantee. Recorded under delegated authority: countersignature pending — no supervisor signature claimed |

| 2026-10-30 | **Pre-scoring alignment to the final 26-Oct-2026 proposal (primary condition, primary population, Linux-only scope).** The final proposal PDF (`Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`, dated 2026-10-26) narrows the study to Linux endpoints, conditions C1–C2 (Random Forest, static features), **C2 vs C1** as the primary comparison, the **rule-surfaced ML-layer FNR** as the primary endpoint, temporal features as an optional secondary extension, and live Wazuh integration/throughput as out of scope (H1–H2 only). This entry records the corresponding pre-scoring alignment: (i) **primary condition** C2 vs C1 (was C4 vs C1 in §8); (ii) **primary population** malicious events surfaced by Wazuh rules (`rule_level > 0`), with the all-event/end-to-end rate retained as a mandatory secondary for RQ1; (iii) **Linux-only confirmatory corpus** — the Linux subset of the A5 calibration IDs (9 sessions: 3 low, 3 moderate, 3 high) is frozen; Windows sessions are excluded from train/calibration/test; C1/C2 are re-run on Linux-only sessions before the test week is scored; (iv) C3–C5/IF and the temporal extension remain implemented but are reported as **exploratory/optional**; Windows results are exploratory only. | The 26-Oct PDF is the authoritative final proposal; the earlier 18-Oct thesis DOCX and pre-registration v1.0 predate it. The final PDF's Table 3.1/§3.6 make C2 vs C1 the calibration-effect comparison and §3.8 defines the ML-layer rate over rule-surfaced events. Aligning before scoring preserves the one-shot test-stream rule and avoids a post-hoc redefinition after seeing test outcomes. The C4 dev result is adverse (held-out all-event FNR 0.891 vs C1 0.883 in the examiner review; dev primary Δ = −0.469); it is disclosed and retained as exploratory, not hidden. Decided from the proposal text and weeks-1–2 development mechanics; **no test-week outcome data existed or was used** (rows 31–34 collected but not scored; no test-week dataset/features were built). | **Primary endpoint re-specified** from C4 vs C1 to **C2 vs C1**, and from all-event to **rule-surfaced ML-layer** FNR. The decision rule (Δ ≥ 50 % success / 25 % partial, one-sided exact McNemar α = 0.05, 95 % bootstrap CI), τ_FP = 5 %, aggregate-budget primary + mandatory per-stratum-matched secondary, and the test-stream-once rule are unchanged. C4 vs C1 is reported as an optional temporal extension with the same statistics; both readings (aggregate and matched) are reported for both contrasts. Code changes are additive flags: `analysis/baseline.py --linux-only`, `analysis/calib_check.py --linux-only`, `analysis/evaluate.py --primary-population {all,rule-surfaced}` (default rule-surfaced); score/threshold semantics unchanged. Linux-only C1/C2 are re-frozen with a new A6 manifest before scoring. Weeks-1–2 Linux-only low-volume events: **3,859 all-event, 151 rule-surfaced**; Appendix A's N ≈ 90–440 is a conservative guide, and the observed C1 rule-surfaced FNR is high, so the test remains adequately powered; the exact test-week N and achieved power are reported with the final scores. Recorded under delegated authority: countersignature pending — NO supervisor signature is claimed. |
| 2026-10-30 | **Pre-scoring fix to the execution-level secondary in `analysis/evaluate.py`.** `execution_level()` inverted the execution-level miss definition: it used `fn_base[m].any()` / `fn_treat[m].any()` as “detected” and then negated it, so an execution was counted as **missed** when **no** malicious event was missed (all detected) and as **detected** when **any** event was missed. The fix defines an execution as missed iff **all** its malicious events are missed — equivalently, detected iff at least one malicious event is alerted — matching the function docstring and thesis §3.8. | The execution-level and clustered lenses are secondary robustness analyses; the event-level primary is unchanged. The bug was found during a pre-scoring review of the frozen code and confirmed with a synthetic case (3 executions: 2 fully detected, 1 fully missed → reported FNR 0.667, correct 0.333). **No test-week score export was read or used.** The dev calibration-slice stats report is re-run only to validate the fix; its event-level primary (C2 vs C1, rule-surfaced low, Δ = 0.237, p = 0.0020) is unchanged. | **Secondary only:** `execution_level`, `end_to_end.execution_level_end_to_end`, and `end_to_end.execution_level_ml_layer` are corrected. Event-level McNemar, bootstrap CIs, per-stratum/per-technique, FP/FPBC, precision/recall/F1/PR-AUC and the primary verdict are unaffected. `analysis/evaluate.py` hash changes; a new A6 manifest is generated before scoring. Recorded under delegated authority: countersignature pending — NO supervisor signature is claimed. |

| 2026-11-01 | **Privacy redaction (non-analytic): the supervisor's name is replaced with `[name withheld]` in this document and throughout the repository history.** | The name is personal data and was removed from the GitHub repository at the candidate's request. The redaction changes text only; no endpoint, threshold, population, decision rule, dataset, label or analysis code is touched. Pre-redaction file SHA-256: `0d5370efccab81205f4bbe834464a7d134f34917180efd4a10ebdb9518cc2a35`. | File hash changes; the pre- and post-redaction hashes are recorded in `docs/pre-registration.sha256`. No effect on the confirmatory analysis. Recorded before row 41 was collected or scored; no test-week outcome data was read or used. |

## Appendix A — Prospective power analysis (confirmed at approval, 2026-10-18)

The primary test is a paired, event-level comparison of FN status (C4 vs C1) on
the low-volume stratum using McNemar (one-sided α = 0.05).

Let p1 = baseline low-volume FNR (C1) and p2 = the rate under C4. Per labeled
low-volume malicious event, the discordant probabilities are
b ≈ p1(1 − p2) (C1 misses, C4 detects) and c ≈ p2(1 − p1) (C4 misses, C1
detects); the approximate noncentrality is z ≈ (b − c)√N / √(b + c)
(N = number of labeled low-volume malicious events).

Sensitivity for detecting a 50 % relative reduction with 80 % power
(one-sided α = 0.05 ⇒ z ≥ 2.80):

| p1 | p2 = p1/2 | N for 80 % power |
|---|---|---|
| 0.40 | 0.20 | ~90 |
| 0.30 | 0.15 | ~130 |
| 0.20 | 0.10 | ~230 |
| 0.10 | 0.05 | ~440 |

Collection sizing: ≥ 12 executions per technique per regime; measured execution
footprints from the pilot series are ≈ 6–10 labeled events (T1548.003, T1068),
≈ 30+ (T1078), ≈ 300–400 (T1548.002; churn-dominated by the attacker's SSH
session — smoke measured 360 in-window / 407 padded). A
conservative ≥ 6 labeled events per execution
yields ≥ 72 labeled low-volume events per technique (≥ ~300 for four
techniques), which is sufficient for the target effect when p1 ≥ ~0.15 and
marginal at p1 ≈ 0.10 — any shortfall is reported as a power limitation rather
than concealed. Observed per-session counts (collections.jsonl) update this
statement **before** the test week; the test-week stream is not examined early.

---

## Appendix B — F1 secondary analyses (normative definitions)

Added via §10 entry 5 before the test week. These are secondary analyses: they
do not change the primary endpoint, the decision rule, or the success
thresholds. All metrics use the same frozen test split and score exports as the
primary; no refit and no threshold change.

### B.1 Primary (unchanged)

The primary endpoint remains §8's relative reduction in the event-level
low-volume ML-layer FNR, C4 vs C1, at the matched 5 % aggregate benign-FP
budget, with the one-sided exact McNemar test and event-level bootstrap CI.
The verdict procedure is unchanged.

### B.2 S1 — execution-level detection

- **Unit:** an included, `capture_verified` execution of a test-week session.
- **Window:** `[t0 − 10 s, t1 + 30 s]` (same geometry as the dataset stage).
- **Detection:** condition c detects execution e iff at least one event whose
  `exec_ids` contains e has `alert_c = 1`. An event in overlapping execution
  windows counts for each execution it is attributed to.
- **Pairing:** the same execution set is used for C1 and C4; FN status is
  paired by `exec_id`.
- **Test:** one-sided exact McNemar, H1 = C4 detects more executions than C1
  (b = C1-miss/C4-detect, c = C1-detect/C4-miss), α = 0.05.
- **CI:** 95 % percentile **session-cluster** bootstrap. Resample test sessions
  with replacement (cluster = `session_id`), 10,000 replicates, recompute
  Δ_exec = 1 − FNR_C4/FNR_C1 on the replicate, and take the 2.5/97.5
  percentiles. Replicates with FNR_C1 = 0 are excluded and the valid count is
  reported. Clustering by session accounts for correlation among executions
  from the same session.
- **Strata:** execution stratum = the session's planned regime (`low` /
  `medium` / `high`, mapped to low/moderate/high), QC-confirmed by measured
  eps.
- **Reporting:** overall, per technique, and per stratum: N executions, N
  sessions, FNR per condition, Δ, b/c, one-sided p, 95 % CI, valid bootstrap
  replicates. This is a secondary lens; the primary verdict is unchanged.

### B.3 S2 — end-to-end rule-stage FNR

- **Rule alert definition:** an event with `rule_id` present (a Wazuh rule
  matched and alerted); `rule_level` is recorded. The main definition uses any
  rule match. Sensitivity: `rule_level ≥ 3` (and ≥ 10 if non-empty).
- **Event-level:** among malicious test events, rule-only FNR = fraction with
  no rule alert; rule-or-ML FNR = fraction with neither a rule alert nor an
  ML alert for condition c (c = C1, C4). Report both, with counts.
- **Execution-level:** execution e is rule-detected iff at least one event in
  its window has a rule alert; rule-or-ML detection is the union. Report
  rule-only and rule-or-ML FNR (C1, C4) and a paired exact McNemar for
  rule+C4 vs rule-only (descriptive; if rule-only FNR = 0, the test is
  uninformative and is reported as such).
- **Interpretation:** a "rule-stage miss" is a malicious event/execution with
  no stock-rule alert; "end-to-end" means the stock rule layer OR the ML layer.
  The rule layer is not at the 5 % FP budget, so rule-combined FP/alert volume
  is reported alongside and is not compared as a matched-budget result.
- **Limitation:** this credits any stock rule match in the window; it is
  generous to the rule layer and is **not** an ATT&CK-technique-specific rule
  coverage metric. A MITRE-mapped rule analysis is out of scope because the
  current dataset does not carry rule MITRE metadata.

### B.4 S3 — alert volume

- **Scope:** all scored test events. ML alerts are the `alert` field at each
  condition's calibrated threshold (C1, C4), i.e. the matched 5 % benign-FP
  operating point. Rule alerts are `rule_id` matches.
- **Metrics:** pooled counts and alerts per 1,000 events; per-session median
  and IQR; per stratum.
- **Comparisons:** C4/C1 (matched-budget, the fair comparison), C4/rule, and
  C1/rule (operational, not budget-matched). Report absolute counts and
  ratios; 95 % percentile session-cluster bootstrap CIs for the ratios
  (resample sessions, sum counts, skip zero denominators, report valid
  replicates). No hypothesis test; descriptive only.

### B.5 Reporting and multiplicity

The primary decision is unchanged. Secondaries are reported regardless of
direction; their p-values are unadjusted and labelled secondary, and no alpha
spending is applied (§8). Confidence intervals are the primary uncertainty
statement. All secondaries are reported separately from the primary table and
are not used to reclassify the primary verdict.
