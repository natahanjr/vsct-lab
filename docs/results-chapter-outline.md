# D2 — Results chapter outline (final-proposal scope)

**Status:** drafting skeleton, 2026-10-30. Built from the authoritative final
proposal PDF (26 Oct 2026), pre-registration v1.0 + §10 entries 1–8, and the
frozen analysis outputs. Numbers are **placeholders** until the one-shot
test-week scoring; this file fixes the tables, figures and claims so the
write-up cannot drift from the pre-registered analysis.

**Scope reminder.** Confirmatory: Linux only, **C1 (RF static + global
threshold) vs C2 (RF static + VSCT)**, primary = pooled low-volume
**rule-surfaced ML-layer** FNR at the matched **aggregate** 5 % FP budget;
per-stratum-matched reading mandatory secondary. C3–C5/IF, temporal features,
Windows, live integration and throughput are exploratory/optional or out of
scope. H1–H2 only.

**Source of every number:** `analysis/out/stats-C2-vs-C1-linux-test.report.json`
(aggregate), `stats-C2-vs-C1-linux-test-matched.report.json` (matched),
`analysis/out/C1-linux-test.report.json`, `C2-linux-test.report.json`, and the
optional `stats-C4-vs-C1-linux-test-exploratory.report.json`. No hand-computed
number enters the chapter.

## 4.1 Corpus, collection and descriptive statistics

**Content.** Linux corpus only: 27 sessions (weeks 1–2 training/calibration;
week 3 test), 9 technique–regime cells × 15 executions. Report the final
counts after row 41: sessions, executions, labelled events, malicious/benign,
per-cell coverage, measured eps and QC. State that Windows rows were collected
in weeks 1–2 but are excluded from the confirmatory corpus (final proposal
§1.6/§3.2; pre-reg §10 entry 8).

**Tables.**
- **Table 4.1 — Corpus by cell.** Rows: 9 Linux cells (T1548.003 / T1068 /
  T1078 × low / moderate / high). Columns: sessions, executions, labelled
  events, malicious, benign, measured eps (mean/range), QC pass.
- **Table 4.2 — Split composition.** Train / calibration / test: sessions,
  executions, events, malicious, benign; calibration IDs listed in an
  appendix, not the body.
- **Table 4.3 — Label and rule-surfacing counts.** Malicious events,
  rule-surfaced (`rule_level > 0`), rule-stage misses (`rule_level == 0`),
  unknown rule level; overall and by stratum. This is the denominator table
  for the ML-layer vs end-to-end distinction.

**Figures.**
- **Figure 4.1 — Volume regimes.** Event-rate distribution per session,
  coloured by stratum, with the low/moderate/high cut-points (< 2, 2–50,
  ≥ 50 eps).
- **Figure 4.2 — Corpus timeline.** Sessions by UTC day, training vs
  calibration vs test, showing the temporal holdout.

**Claims to avoid.** Do not call the corpus “1,045,536 events” after the test
week; that is the weeks-1–2 figure. Use the final post-row-41 count. Do not
claim the Windows rows are part of the confirmatory design.

## 4.2 Baseline characterisation (RQ1)

**Content.** C1 is the replicated baseline: Random Forest on static features
with a single global threshold at the 5 % aggregate calibration budget. Report
its test-stream behaviour by stratum, per technique, and at event vs execution
level. Separate the **ML-layer** rate (rule-surfaced malicious events the ML
layer suppressed) from the **end-to-end** rate (adds rule-stage misses). The
rule-stage miss rate is a property of the Wazuh rules, not of the ML layer;
state this explicitly.

**Tables.**
- **Table 4.4 — C1 test performance.** Overall and by stratum: n malicious
  (all-event / rule-surfaced), FNR (all-event / ML-layer), achieved FPR,
  precision/recall/F1, PR-AUC. Include execution-level FNR (all-event and
  ML-layer).
- **Table 4.5 — Rule-stage vs ML-layer decomposition.** Rule-stage miss rate,
  ML-layer FNR, end-to-end FNR; by stratum and technique. This is the RQ1
  answer: how much of the FN problem is rule-stage vs scoring-stage.

**Figures.**
- **Figure 4.3 — FNR by volume regime.** C1 all-event and ML-layer FNR across
  low/moderate/high, with 95 % bootstrap CIs.
- **Figure 4.4 — Rule-stage vs ML-layer.** Stacked decomposition of malicious
  events into detected / ML-layer miss / rule-stage miss, by stratum.

**Key sentence template.** “At the global 5 % aggregate budget, C1 missed
__ % of low-volume rule-surfaced malicious events (95 % CI __–__); the
all-event rate was __ %, of which __ percentage points were rule-stage
misses that no ML layer can recover.”

## 4.3 Primary confirmatory result (RQ2 / H1)

**Content.** The one-shot C2 vs C1 comparison on the untouched week-3 stream.
Primary population: low-volume rule-surfaced malicious events. Primary
reading: aggregate 5 % FP budget, each arm at its calibrated operating point.
Report Δ = 1 − FNR_C2 / FNR_C1, 95 % bootstrap CI, one-sided exact McNemar
(b = C1 miss & C2 detect; c = C2 miss & C1 detect), p, and the pre-specified
verdict (success Δ ≥ 50 % & p < 0.05; partial 25–50 % & p < 0.05; otherwise
not achieved). State the test-stream-once rule and that no test outcome was
used to choose the reading.

**Tables.**
- **Table 4.6 — Primary endpoint.** n, FNR_C1, FNR_C2, Δ, 95 % CI, McNemar
  b/c, p, verdict. Include the mandatory per-stratum-matched reading in the
  same table (separate rows), not a separate appendix.
- **Table 4.7 — Discordance and execution-level lenses.** Event-level 2×2
  (both detect / C1-only miss / C2-only miss / both miss), execution-level
  paired test, execution-clustered bootstrap CI for Δ. Label the
  execution-level test as secondary.
- **Table 4.8 — Achieved FP at the primary operating point.** Per-stratum FPR
  for C1 and C2, τ = 5 %, coverage, deviation; aggregate FP. This is required
  by the final proposal (“both readings are reported with achieved
  per-stratum FPRs, even if they disagree in sign”).

**Figures.**
- **Figure 4.5 — Primary effect.** Δ with 95 % CI, success/partial thresholds
  marked; annotate the verdict.
- **Figure 4.6 — Paired outcomes.** Discordance counts (b vs c) and the
  event-level FNR pair.

**Contingency.** If the primary is not significant or is adverse, the chapter
reports it as the result. Do not switch to the matched reading, C4, a
different stratum, or a post-hoc subgroup. The matched reading is co-reported
regardless of sign; if the two readings disagree, say so and explain the
budget-allocation asymmetry (final proposal §3.8).

## 4.4 Calibration and false-positive budget (H2)

**Content.** H2: VSCT keeps per-stratum FPR at or below τ_FP = 5 % while the
global baseline only constrains the aggregate. Report achieved FPR per stratum
with binomial/bootstrap CIs, coverage (whether the calibration slice met
N_min = 40), the allocation shares a_s = FP_s / Σ FP_s, and the concentration
ratio C = max_s(FPR_s / τ). FPBC is descriptive, not an additional
alpha-spending endpoint.

**Tables.**
- **Table 4.9 — Per-stratum FPR and coverage.** C1, C1@matched-budget, C2:
  n benign, FP count, FPR, 95 % CI, deviation from τ, coverage flag.
- **Table 4.10 — FPBC allocation.** a_s by stratum, C, worst stratum, for
  every condition under both budget readings.

**Figures.**
- **Figure 4.7 — FPR vs τ.** Per-stratum FPR with CIs and the 5 % ceiling.
- **Figure 4.8 — Error-budget allocation.** Stacked a_s shares for C1, C1@
  matched, C2.

**Key sentence template.** “C2 held every adequately calibrated stratum at or
below 5 % (max FPR __ %, C = __), whereas C1’s aggregate-compliant threshold
placed __ % of its false positives in the __ stratum (C = __).”

## 4.5 Secondary and exploratory analyses

**Content.** Pre-specified secondaries first, then clearly labelled
exploratory material. Do not let exploratory results crowd the primary.

**Secondary (pre-specified).**
- Per-technique Δ, p, CI (low/moderate/high; all-event and rule-surfaced).
- High-volume stratum: FNR and FP; state whether the calibration effect
  persists, weakens or reverses.
- Precision, recall, F1, PR-AUC for both populations (all-event and
  rule-surfaced/ML-layer).
- Alert-volume reduction vs the rule-based Wazuh baseline.
- Execution-level and end-to-end views (already in Tables 4.5/4.7).
- Multiplicity statement: one primary endpoint; secondaries are descriptive
  and not alpha-spending.

**Exploratory/optional (label explicitly).**
- C3/C4/C5/IF comparisons; C4 vs C1 temporal extension. The adverse C4 dev
  result (all-event FNR 0.883 → 0.824; rule-surfaced ML-layer 0.799 → 0.821;
  rule-stage miss rate 84.8 %) is disclosed here, not hidden. Do not present
  it as a confirmatory result.
- Windows rows, if mentioned at all, are exploratory and out of confirmatory
  scope.
- Temporal-feature ablation, if run, is exploratory.

**Tables/figures.**
- **Table 4.11 — Per-technique and high-volume secondaries.**
- **Table 4.12 — Secondary effectiveness (precision/recall/F1/PR-AUC).**
- **Table 4.13 — Exploratory conditions.** C3/C4/C5/IF and C4 vs C1, with a
  clear “exploratory” caption.
- **Figure 4.9 — Per-technique Δ forest plot** (secondary).
- **Figure 4.10 — Exploratory C4 vs C1** (optional; only if run).

## 4.6 Operational measurement (descriptive, post-freeze)

**Content.** Per-event scoring and thresholding latency p50/p95, plus CPU and
memory of the scoring component, measured after the freeze on the reference
host. No throughput, no live-pipeline overhead, no write-back. Compare
descriptively to the base study’s sub-100 ms figure only if the measurement is
comparable; otherwise report absolute numbers and state the difference in
scope.

**Table 4.14 — Scoring/thresholding latency and resource use.** p50, p95,
mean, n; CPU %, peak RSS; host/CPU model, Python/sklearn versions. State
whether the measurement includes feature extraction (it should not, if the
claim is scoring/thresholding only).

## 4.7 Summary of results and hypothesis verdicts

**Content.** One page. Answer RQ1, RQ2, H1, H2 directly. Table 4.15 maps each
hypothesis to its test, estimate, CI, p, verdict and the table/figure where it
is reported. State the confirmatory verdict without hedging; put limitations
in Chapter 5.

**Table 4.15 — Hypothesis verdicts.**
| Hypothesis | Test | Estimate | 95 % CI | p | Verdict |
|---|---|---|---|---|---|
| H1: C2 reduces low-volume ML-layer FNR vs C1 at matched aggregate budget | one-sided exact McNemar, event level | Δ = __ | __–__ | __ | supported / partial / not supported |
| H2: C2 holds per-stratum FPR ≤ τ | per-stratum FPR + C | max FPR __, C __ | __–__ | descriptive | supported / partial / not supported |

## Chapter 5 — Discussion (skeleton)

5.1 **Interpretation of the primary result.** What the Δ means operationally;
why the rule-surfaced denominator is the right ML-layer quantity; what the
end-to-end rate adds.

5.2 **Why volume-stratified calibration does (or does not) help.** Connect the
result to the detection asymmetry: global threshold spends its budget where
benign volume is high; VSCT spends it per stratum. If the effect is small,
explain the ceiling imposed by the rule stage and the low rule-surfaced
denominator.

5.3 **Relation to prior work and the base study.** Replication fidelity
(static features, RF, global threshold), differences from the published
baseline, and why the comparison is conservative.

5.4 **Threats to validity.** Internal (simulated attacks, single testbed),
external (Linux only, one SOC-like environment), construct (stealth/low-volume
operational definitions; rule-surfaced vs end-to-end), conclusion (rare,
clustered events; execution-level dependence; power).

5.5 **Limitations.** Single testbed; Linux only; static features; no live
Wazuh integration; no throughput; no online drift adaptation; rule-stage
ceiling; calibration slice size; Windows excluded. Each limitation states
whether it bounds the primary claim or only generalization.

5.6 **Implications for practice.** When per-stratum calibration is worth it;
how to deploy the offline component; what operators should monitor (per-
stratum FPR, coverage, rule-stage miss rate).

5.7 **Future work.** Temporal/behavioural features (optional extension), live
integration, drift-adaptive recalibration, other SIEMs/endpoints, external
validation, cost-sensitive thresholds.

5.8 **Conclusion.** One paragraph: the study asked whether volume-adaptive
conformal calibration reduces stealthy priv-esc false negatives without
breaking the FP budget; the answer is the Chapter 4 verdict; the contribution
is the method, the frozen evaluation, and the reference implementation.

## Appendix material (not body)

- Calibration IDs and test IDs; exact `--calib-rule` / `--test-rule` strings.
- Full per-cell counts, QC logs, exclusion/replacement log.
- Analysis-code manifest and hash-chain verification.
- Exploratory condition tables (C3/C4/C5/IF, Windows) and the adverse C4 dev
  result.
- Reproducibility commands (`docs/run-recipe.md`).

## Writing rules

1. Every confirmatory number comes from the frozen `linux-test` reports; no
   number is copied from a dev/calibration run.
2. The primary is C2 vs C1, rule-surfaced ML-layer, aggregate budget. The
   matched reading is mandatory secondary, never a substitute.
3. Label every non-confirmatory result “exploratory” in the caption, not just
   the text.
4. Report adverse and null results; do not switch endpoints, strata or
   populations after seeing the test stream.
5. Keep the rule-stage vs ML-layer distinction visible in every FNR table.
6. Do not claim live integration, throughput, Windows or temporal-feature
   benefits in the confirmatory chapters.
