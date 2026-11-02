# Exploratory temporal-C2 result — 9-session Linux test week (2026-11-03)

Status: **exploratory / off-protocol**. This does **not** replace the frozen
confirmatory static-C2 result (`stats-C2-vs-C1-linux-test.report.json`,
Δ = 0.250, verdict `not_achieved`).

## Configuration

| Item | Value |
|---|---|
| Condition | `--features all --threshold stratum --learner rf` (printed as `X`, off-protocol) |
| Features | 189 (158 static + 31 temporal) |
| Trees | 300, `random_state=42` |
| Threads | `VSCT_RF_NJOBS=-1` (8-core exploratory rerun; frozen default is `n_jobs=1`) |
| Calibration | 9 frozen sessions |
| Test | 9 sessions (3 low, 3 medium, 3 high) |
| Scores | `analysis/out/scores-C2-linux-test-temporal.ndjson.gz` (sha256 `31e39a56…`) |
| Reports | `stats-C2-temporal-vs-C1.report.json`, `stats-C2-temporal-vs-C1-matched.report.json` |

The run was killed once after 112 min single-threaded and rerun on 8 cores.
Thread count changes sklearn reduction order at machine epsilon; decisions are
unchanged in practice but the export is not byte-identical to a 1-thread run.

## Primary endpoint (low stratum, rule-surfaced, n = 77)

| Reading | FNR C1 | FNR C2-temporal | Δ | 95% CI | McNemar | p | Verdict |
|---|---|---|---|---|---|---|---|
| As calibrated (aggregate FP 6.7 %) | 0.519 | 0.000 | **1.000** | degenerate | b=40 c=0 | 9.1e-13 | success |
| Post-hoc 5 % aggregate FP (global thr) | 0.519 | 0.052 | **0.900** | [0.800, 0.977] | b=36 c=0 | 1.5e-11 | success |

Reference: static-C2 confirmatory Δ = 0.250, low FNR 0.390.

## Two problems that must be reported alongside the headline

### 1. The calibrated stratum thresholds blow the FP budget

- Achieved aggregate FP: **6.7 %** vs τ_FP = 5 % (C1: 4.2 %).
- FPBC concentration: **C = 1.63, worst stratum = low** (low FPR 8.15 %).
  C1: C = 0.90.
- Cause: the low stratum has only 2,664 benign calibration points, so its
  95th-percentile threshold (0.887) does not transfer; test low FPR is 8.15 %.
- A single global threshold at 5 % aggregate FP is nearly FPBC-compliant
  (low 1.82 %, moderate 4.17 %, high 5.25 %; C = 1.05) and still gives
  Δ = 0.900.

**Design implication (proposal is unsubmitted):** per-stratum thresholds for
strata with few benign points should be shrunk/pooled toward the global
threshold, or replaced by a global threshold with a documented allocation.

### 2. The effect is dominated by attack-only service accounts

Low rule-surfaced malicious events, split by resolved entity user:

| Entity user group | n | C1 detected | C2-temporal detected |
|---|---|---|---|
| `labuser` / `svc-backup` (never benign in corpus) | 67 | 37 (FNR 0.448) | **67 (FNR 0.000)** |
| `root` (also occurs benignly) | 10 | 0 (FNR 1.000) | 6 (FNR 0.400) |

Temporal features are keyed on `(agent, user)` 60 s buckets, so an account that
never emits benign traffic is trivially separable via `temp.count_60` /
`temp.z_count`. Excluding attack-only accounts:

- n = 10, FNR C1 = 1.000 → C2 = 0.400, Δ = **0.600**, b=6 c=0, p = 0.0156.

So the direction of the effect survives, but the magnitude is inflated by an
entity-identity artifact and the residual sample is tiny.

## Not leakage, but not clean generalisation either

- Temporal features are causal: EWMA state is updated forward in time across
  days; the only future-looking component is intra-bucket (60 s) batching,
  which is documented in `features.py` §docstring.
- No label-derived features. The problem is dataset design: dedicated attack
  accounts with zero benign presence.
- Recommended sensitivity analyses before this can be a confirmatory claim:
  1. entity-held-out evaluation (train without `labuser`/`svc-backup`, test on
     them) — tests whether behaviour, not identity, drives detection;
  2. entity-normalised features (drop entity-level counts, keep
     agent-agnostic burst/gap features);
  3. report Δ on entities with benign presence as the primary low-stratum
     reading, with attack-only accounts as a separate secondary.

## Rows 46–51

Still uncollected. They add 6 low-volume sessions (3 more per account) and
therefore more attack-only-account events, which will **strengthen the
confounded reading** rather than resolve it. Priority should go to the
entity-held-out check, not to more sessions of the same design.
