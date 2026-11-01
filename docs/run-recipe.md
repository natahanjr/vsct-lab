# Analysis — official run recipe (final-proposal path · A6 · test week)

**Status:** re-based **2026-10-30** on the authoritative final proposal PDF
(26 Oct 2026). The confirmatory path is **Linux only, C1 vs C2, Random
Forest, static features, rule-surfaced ML-layer primary**. C3–C5/IF, the
temporal extension and Windows are exploratory/optional. The pre-registration
v1.0 §8 C4-vs-C1 text is superseded for the confirmatory analysis by **§10
entry 8**; the §10 log remains append-only.

Notation: `PY=~/.venvs/vsct-analysis/bin/python`, run everything from
`~/vsct-lab`. Tags: `linux-w12` = Linux-only A5 full-corpus runs (weeks 1–2),
`linux-test` = post-freeze test-week scoring.

## 0. Boundary and prerequisites

- A5 opens when the weeks 1–2 corpus is complete (row 30). The Linux-only
  A5 calibration slice is the **Linux subset of the A5 calibration IDs**
  (9 sessions: 3 low, 3 moderate, 3 high), not a re-applied `last-per-cell`
  rule. Exact IDs:

```text
20261021T173151-low-ep2-t1548_003
20261021T174923-low-ep2-t1068
20261022T173006-low-ep1-t1078
20261023T173005-medium-ep2-t1548_003
20261023T174737-medium-ep2-t1068
20261024T214308-medium-ep1-t1078
20261025T210059-high-ep2-t1548_003
20261025T211834-high-ep2-t1068
20261027T031214-high-ep1-t1078
```

- The frozen protocol (`docs/pre-registration.md` + its `.sha256` chain) is
  never edited except via the §10 append-only log.
- Pinned environment: `analysis/requirements.txt` (verify:
  `PY -c "import numpy, sklearn, scipy"`).
- `data/raw/<day>/manifest.json` exists for every corpus day.

## 1. A5 — Linux-only full-corpus regeneration (weeks 1–2)

```bash
PY=~/.venvs/vsct-analysis/bin/python

# 1a. Steps 1-2 - canonical events + labeled dataset (deterministic)
$PY analysis/parser.py
$PY analysis/dataset.py

# 1b. Step 3 - rebuild the vocabulary from the FULL weeks 1-2 corpus, then
#     the features (this vocabulary is the frozen one)
$PY analysis/features.py --build-vocab

# 1c. Confirm the Linux-only calibration slice
$PY analysis/calib_check.py --linux-only \
    --calib-rule ids:20261021T173151-low-ep2-t1548_003,20261021T174923-low-ep2-t1068,20261022T173006-low-ep1-t1078,20261023T173005-medium-ep2-t1548_003,20261023T174737-medium-ep2-t1068,20261024T214308-medium-ep1-t1078,20261025T210059-high-ep2-t1548_003,20261025T211834-high-ep2-t1068,20261027T031214-high-ep1-t1078
#   -> expect PASS: low / moderate / high all >= 40 benign calibration points.
```

**Warning.** Do **not** use `--calib-rule last-per-cell` on the grown corpus:
after the test week starts, it selects the newest low-volume sessions — which
are test-week sessions — into calibration. The 9 IDs above are the frozen
Linux-only slice.

## 2. A5 Linux-only condition runs (tag `linux-w12`)

Confirmatory runs (C1 and C2 only):

```bash
CALIB="20261021T173151-low-ep2-t1548_003,20261021T174923-low-ep2-t1068,20261022T173006-low-ep1-t1078,20261023T173005-medium-ep2-t1548_003,20261023T174737-medium-ep2-t1068,20261024T214308-medium-ep1-t1078,20261025T210059-high-ep2-t1548_003,20261025T211834-high-ep2-t1068,20261027T031214-high-ep1-t1078"

$PY analysis/baseline.py --linux-only --features static --threshold global \
    --learner rf --calib-rule "ids:$CALIB" --save-scores --tag linux-w12
$PY analysis/baseline.py --linux-only --features static --threshold stratum \
    --learner rf --calib-rule "ids:$CALIB" --save-scores --tag linux-w12
```

Optional/exploratory (not part of the confirmatory manifest): the temporal
extension C4 and the other learners can be run with `--features all
--threshold stratum --learner xgb`, etc., using the same Linux-only filter
and calibration IDs.

**Freeze gates (if run).** `analysis/feature_admission.py` and
`analysis/freeze_gates.py` remain the A5 methodological gates. The
confirmatory C1/C2 pair does not depend on XGBoost; if the gates are run,
record the result in `docs/a5-a6-runsheet.md` and do not pass a failure
silently.

Paired dev evaluation (calibration slice; `dev: true`, not a result):

```bash
$PY analysis/evaluate.py \
    --base analysis/out/scores-C1-linux-w12.ndjson.gz \
    --treat analysis/out/scores-C2-linux-w12.ndjson.gz \
    --split calib --primary-population rule-surfaced --budget aggregate \
    --name C2-vs-C1-linux-w12-calib
```

## 3. A6 — freeze (Linux-only confirmatory path)

Generate the manifest from the **test-free** Linux-only C1/C2 reports, the
9 calibration IDs, and the frozen vocab:

```bash
$PY analysis/freeze_manifest.py \
    --reports analysis/out/C1-linux-w12.report.json \
              analysis/out/C2-linux-w12.report.json \
    --calib-ids 20261021T173151-low-ep2-t1548_003,20261021T174923-low-ep2-t1068,20261022T173006-low-ep1-t1078,20261023T173005-medium-ep2-t1548_003,20261023T174737-medium-ep2-t1068,20261024T214308-medium-ep1-t1078,20261025T210059-high-ep2-t1548_003,20261025T211834-high-ep2-t1068,20261027T031214-high-ep1-t1078 \
    --raw \
    --note "Final 26-Oct proposal: Linux-only C1 vs C2; pre-reg §10 entry 8" \
    --out docs/analysis-code.sha256
```

The manifest records: sha256 of every `analysis/*.py`, `requirements.txt`,
the frozen `features.vocab.json`, the C1/C2 reports + their score exports
(embedded hashes cross-checked — mismatch aborts), `data/raw/*/manifest.json`,
plus the calibration rule, the frozen session ids, and the learner params as
comments. Verify at any time from the repo root:

```bash
python3 collection/verify-manifest.py
```

The verifier hashes analysis files directly and checks each raw archive against
the content hash recorded in its `manifest.json` (the manifest's `pulled_at`
is mutable and is not treated as frozen).

**After this step the analysis code and vocabulary are frozen.** Any later
change is a post-freeze change: log it in `docs/pre-registration.md` §10
(exploratory if it touches the primary endpoint).

## 4. Test week — post-freeze scoring (tag `linux-test`)

After the Linux test rows have run (rows 31–33, 35–37, 39–41; rows 34, 38,
42–45 are Windows and out of confirmatory scope) and their raw pulls exist:

```bash
# 4a. Steps 1-3 - NO --build-vocab: the frozen vocabulary is used as-is
$PY analysis/parser.py
$PY analysis/dataset.py
$PY analysis/features.py

# 4b. Freeze check FIRST - code and frozen files must match the manifest
python3 collection/verify-manifest.py

# NOTE: the nightly catch-up pull rewrites `pulled_at` in an existing
# data/raw/<day>/manifest.json even when the archive bytes are unchanged.
# The verifier above checks analysis files strictly and raw archives by their
# recorded content hash, so a mutable `pulled_at` does not break the freeze.

# 4c. Materialize the session rules
#     calib: the 9 frozen Linux IDs above
#     test : the 9 official Linux W3 sessions (rows 31-33, 35-37, 39-41)
#            take their session_ids from labels/collections.jsonl
$PY analysis/calib_check.py --linux-only \
    --calib-rule ids:<9 Linux A5 ids> \
    --test-rule ids:<9 Linux test session ids>
#   -> sanity: calibration benign counts unchanged; test split = exactly the
#      9 Linux sessions (45 executions); nothing missing

# 4d. Confirmatory condition runs (same flags as §2) + pinned rules + tag:
$PY analysis/baseline.py --linux-only --features static --threshold global \
    --learner rf --calib-rule "ids:<9 Linux A5 ids>" \
    --test-rule "ids:<9 Linux test session ids>" --save-scores --tag linux-test
$PY analysis/baseline.py --linux-only --features static --threshold stratum \
    --learner rf --calib-rule "ids:<9 Linux A5 ids>" \
    --test-rule "ids:<9 Linux test session ids>" --save-scores --tag linux-test

# 4e. Primary (C2 vs C1, rule-surfaced ML-layer) + mandatory secondaries
$PY analysis/evaluate.py \
    --base analysis/out/scores-C1-linux-test.ndjson.gz \
    --treat analysis/out/scores-C2-linux-test.ndjson.gz \
    --split test --primary-population rule-surfaced --budget aggregate \
    --name C2-vs-C1-linux-test
$PY analysis/evaluate.py \
    --base analysis/out/scores-C1-linux-test.ndjson.gz \
    --treat analysis/out/scores-C2-linux-test.ndjson.gz \
    --split test --primary-population rule-surfaced --budget matched \
    --name C2-vs-C1-linux-test-matched

# Optional/exploratory temporal extension (C4 vs C1), same stream:
$PY analysis/evaluate.py \
    --base analysis/out/scores-C1-linux-test.ndjson.gz \
    --treat analysis/out/scores-C4-linux-test.ndjson.gz \
    --split test --primary-population rule-surfaced --budget aggregate \
    --name C4-vs-C1-linux-test-exploratory
```

**Warning (leakage).** Never re-apply `--calib-rule last-per-cell` at test
time: `select_splits` reserves calibration from *all* included sessions, so
on the weeks 1–3 corpus it would pick test-week sessions into calibration
(contaminating thresholds and shrinking the test stream). The frozen id list
pins calibration exactly.

**Integrity spot-check (4d → 4e).** For the `linux-test` runs, every weeks
1–2 day in `report["inputs"]["days"]` must carry the same sha256 as in the
`linux-w12` reports (the features for old days must be byte-identical); the
`linux-test` reports gain only the new days. Any mismatch = post-freeze
change → §10 log before scoring.

## 5. Records

- Reports: `analysis/out/<cond>-<tag>.report.json` (+ `scores-*.ndjson.gz`)
- Stats: `analysis/out/stats-<name>.report.json`
- Freeze: `docs/analysis-code.sha256` (generated in §3, verified in §4b)
- Deviations: `docs/pre-registration.md` §10 + `docs/remaining-work.md` note
- Final scope: `docs/final-proposal-comparison-20261030.md`,
  `docs/thesis-alignment.md`, `docs/deviation-table.md` rows 19–22
