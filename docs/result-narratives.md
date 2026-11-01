# Result narratives for Chapters 4–5

**Purpose.** Pre-write the three possible outcomes now, before the one-shot test score, so
that Tuesday's number only fills in placeholders. Writing after seeing the result invites
post-hoc framing; writing before it protects the pre-registered reading.

**Status:** draft, 1 Nov 2026. Uses placeholders in braces. Preliminary numbers quoted
below are from the **calibration slice** (`dev: true`) and must never be presented as
confirmatory.

**Decision rule (pre-registration §8, unchanged):**

| Verdict | Condition |
|---|---|
| **Success** | Δ ≥ 50% **and** one-sided p < 0.05 |
| **Partial** | 25% ≤ Δ < 50% **and** p < 0.05 |
| **Not achieved** | Δ < 25%, or p ≥ 0.05, or Δ < 0 |

Δ = 1 − FNR_C2(low) / FNR_C1(low), rule-surfaced ML-layer population, aggregate 5% budget.

---

## Invariant text (identical in all three scenarios)

These paragraphs do not depend on the verdict. Write them once.

### H2 / allocation (always reported)

> Per-stratum false-positive rates were compared with the 5% target under both the
> aggregate and the matched-budget readings. The global threshold met the aggregate
> constraint while deviating from the target within strata; the concentration ratio
> C = max_s(FPR_s/α) quantifies the worst allocation. VSCT, by construction, enforces the
> ceiling in every stratum, and its empirical per-stratum rates are reported alongside the
> deviations rather than only in aggregate. On the calibration slice this pattern was
> already visible — C1 low-stratum FPR {C1_LOW_FPR}, C2 low-stratum FPR {C2_LOW_FPR} —
> and the confirmatory run tests whether it holds on unseen sessions.

### Execution-level secondary (always reported)

> Because a SOC responds to executions rather than to individual events, an execution was
> scored as detected if at least one of its malicious events was surfaced. The
> event-level and execution-level readings answer different operational questions and are
> reported separately. On the calibration slice both arms detected 10 of 14 low-volume
> executions (Δ = 0), which is a warning that event-level gains need not translate into
> execution-level gains; the confirmatory run reports both.

### Boundary condition (always reported)

> The high-volume stratum bounds the method. Where the Random Forest scores do not
> separate malicious from benign events, no threshold — global or stratified — can recover
> the misses: both arms sat at approximately 99.4% FNR in the high stratum on the
> calibration slice. VSCT is a calibration layer, not a detector; its contribution is
> confined to regimes where the global threshold mis-spends the false-positive budget.

### Limitations (always reported)

> Single testbed, synthetic ATT&CK-mapped executions, Linux endpoints only, offline
> evaluation, one temporal holdout, no drift adaptation, and labels assigned by the
> experimenter rather than by the SIEM under test. Generality beyond this testbed is not
> claimed.

---

## Scenario A — Success (Δ ≥ 50%, p < 0.05)

### Verdict sentence

> At the matched 5% aggregate false-positive budget, volume-stratified conformal
> thresholding reduced the low-volume rule-surfaced false-negative rate from
> {FNR_C1} to {FNR_C2}, a relative reduction of {DELTA} (95% CI {CI_LO}–{CI_HI};
> one-sided exact McNemar p = {P}; b = {B}, c = {C}). The pre-registered success
> criterion (Δ ≥ 50%, p < 0.05) is met.

### Abstract results sentence

> VSCT met the pre-registered success criterion, reducing low-volume false negatives by
> {DELTA} at an unchanged false-positive budget, while bringing per-stratum false-positive
> rates closer to the 5% target than the global threshold.

### Chapter 4 emphasis

- Lead with the primary contrast and the success verdict; put the allocation table second.
- Report the execution-level secondary immediately after the event-level result, even if
  it is weaker — the contrast is informative.
- Report the high stratum as the boundary, not as a failure.

### Chapter 5 emphasis

- Mechanism: the global threshold under-spends the budget in quiet periods; VSCT spends
  it, so recall rises without extra false positives in aggregate.
- Contribution claim: calibrated operating-point selection, demonstrated with a
  pre-registered test.
- Do **not** claim a new detector, sequence modelling, or drift robustness.

### Defence Q&A

> **Q: Why only 50%?** A: It was the pre-registered practical target, set before the test
> week. The observed effect exceeded it; the partial band was pre-specified for the
> alternative.
>
> **Q: Does this generalise?** A: Not beyond one testbed and Linux endpoints. The design
> supports a claim about this failure mode under controlled volume regimes, not a general
> claim about all SIEMs.

---

## Scenario B — Partial (25% ≤ Δ < 50%, p < 0.05)

### Verdict sentence

> At the matched 5% aggregate false-positive budget, VSCT reduced the low-volume
> rule-surfaced false-negative rate from {FNR_C1} to {FNR_C2}, a relative reduction of
> {DELTA} (95% CI {CI_LO}–{CI_HI}; one-sided exact McNemar p = {P}). This is a
> statistically significant reduction that falls in the pre-registered **partial** band
> (25–50%) and below the 50% success target.

### Abstract results sentence

> VSCT produced a statistically significant but partial reduction in low-volume false
> negatives ({DELTA}), below the pre-registered 50% target, while improving per-stratum
> false-positive allocation relative to the global threshold.

### Chapter 4 emphasis

- Report the number first, verdict second, interpretation third. Do not bury the shortfall.
- Explicitly state that this was the pre-registered partial outcome, not a post-hoc
  reinterpretation.
- Give the allocation result equal prominence: it is the contribution that survives the
  effect size.

### Chapter 5 emphasis

- Mechanism works in the predicted direction, but the magnitude is limited by score
  separability — the calibration layer can move the operating point only as far as the
  score distribution allows.
- Contribution claim: a calibrated, budget-aware operating point with a measured, bounded
  effect, plus the allocation framework.
- Frame as "how much calibration can buy, and where it stops", not as a failed 50%.

### Defence Q&A

> **Q: You did not hit your target. Is the thesis a failure?** A: The proposal set an
> ambitious target and pre-registered a partial band. The observed effect is significant
> and falls in that band; the pre-registered decision rule is what makes the result
> interpretable rather than rhetorical.
>
> **Q: Why not tune to reach 50%?** A: Because tuning after seeing test data would
> invalidate the test. The frozen manifest and one-shot rule are the evidence that the
> number is honest.

---

## Scenario C — Not achieved (Δ < 25%, or p ≥ 0.05)

Includes three sub-cases: small positive effect, null, and negative.

### Verdict sentence (small positive, p < 0.05)

> VSCT reduced the low-volume rule-surfaced false-negative rate by {DELTA} (95% CI
> {CI_LO}–{CI_HI}; p = {P}), below the 25% lower bound of the pre-registered partial band.
> The pre-registered criterion is therefore **not achieved**.

### Verdict sentence (null, p ≥ 0.05)

> The difference between VSCT and the global threshold in low-volume rule-surfaced
> false-negative rate was {DELTA} (95% CI {CI_LO}–{CI_HI}; p = {P}), which does not meet
> the pre-registered significance requirement. The hypothesis is **not supported**.

### Verdict sentence (negative)

> VSCT **increased** the low-volume false-negative rate relative to the global threshold
> (Δ = {DELTA}; 95% CI {CI_LO}–{CI_HI}; p = {P}). The hypothesised direction is not
> supported, and the mechanism is re-examined in the discussion.

### Abstract results sentence

> Contrary to the pre-registered hypothesis, VSCT did not achieve the target reduction in
> low-volume false negatives ({DELTA}; 95% CI {CI_LO}–{CI_HI}; p = {P}). The per-stratum
> allocation analysis nonetheless showed {ALLOCATION_FINDING}, and the high-volume
> boundary was confirmed.

### Chapter 4 emphasis

- Report the primary result plainly in the first paragraph, with the verdict word.
- Do not add exploratory analyses designed to rescue the headline. Secondaries are
  reported as pre-specified or clearly labelled exploratory.
- Present the allocation and execution-level results in full; they carry the chapter.

### Chapter 5 emphasis

- This is the hardest chapter to write and the most important to write honestly.
- Explain *why* the mechanism did not produce the expected magnitude: score separability,
  stratum boundary effects, threshold estimation variance at small n, class overlap.
- Contribution claim shifts to: a rigorous test of a plausible mechanism that returned a
  negative result, plus a measurement framework (FPBC) that explains when such
  calibration can work.
- Explicitly reject the "failed experiment" framing: a pre-registered negative result is a
  result.

### Defence Q&A

> **Q: So your method does not work?** A: It did not produce the pre-registered effect on
> this testbed. What the study establishes is narrower and still useful: where the global
> threshold mis-allocates the budget, and where score separability, not calibration, is the
> binding constraint.
>
> **Q: Would a different threshold have worked?** A: Possibly, but choosing it after
> seeing the test data would make the result unfalsifiable. That option was deliberately
> removed by the freeze.

---

## Placeholders to fill on scoring day

| Placeholder | Source |
|---|---|
| `{DELTA}`, `{CI_LO}`, `{CI_HI}`, `{P}`, `{B}`, `{C}` | `stats-C2-vs-C1-linux-test.report.json` → `primary` |
| `{FNR_C1}`, `{FNR_C2}` | same file → `primary.fnr_base`, `primary.fnr_treat` |
| `{C1_LOW_FPR}`, `{C2_LOW_FPR}` | same file → `fp.C1.by_stratum.low.rate`, `fp.C2...` |
| `{ALLOCATION_FINDING}` | same file → `fp.*.allocation` (shares, C, worst stratum) |
| Execution-level numbers | same file → `execution_level` |

## What must not appear in any scenario

- "50% reduction was achieved" unless Δ ≥ 50% **and** p < 0.05.
- "The method reduces false positives" — the budget is matched, not reduced.
- Dropping the high stratum, or reporting only the aggregate budget.
- Any threshold, feature or endpoint change after the freeze.
- The 49.9% pilot figure presented as a final finding (see advisor summary correction).
