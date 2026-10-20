# Analysis — official run recipe (A5 · A6 · test week)

**Status:** draft v0 (2026-10-19) — prepared for the A6 freeze window
(remaining-work.md A6 checklist, "Official run recipe"). Fixes the exact
commands, tags, and hash steps so the frozen record is reproducible. Review
at the A5 window; nothing here is confirmatory until the freeze (A6).

Notation: `PY=~/.venvs/vsct-analysis/bin/python`, run everything from
`~/vsct-lab`. Tags: `w12` = A5 full-corpus runs (weeks 1–2), `test` =
post-freeze test-week scoring.

## 0. Boundary and prerequisites

- A5 opens when the weeks 1–2 corpus is complete (session row 30; see the
  freeze-vs-pacing decision in remaining-work.md A6 — if rows 30 and 31 fall
  in one nightly batch, run row 30 as a documented early manual session
  first).
- The frozen protocol (`docs/pre-registration.md` + its `.sha256` chain) is
  never edited except via the §10 append-only log.
- Pinned environment: `analysis/requirements.txt` (verify:
  `PY -c "import numpy, sklearn, xgboost, scipy"`).
- `data/raw/<day>/manifest.json` exists for every corpus day (nightly cron
  pulls; repair with `./pull-archives.py --date YYYY-MM-DD` if missing).

## 1. A5 — full-corpus regeneration (weeks 1–2)

```bash
PY=~/.venvs/vsct-analysis/bin/python

# 1a. Steps 1-2 - canonical events + labeled dataset (deterministic; rebuilds
#     per-day outputs from the immutable raw pulls)
$PY analysis/parser.py
$PY analysis/dataset.py

# 1b. Step 3 - rebuild the vocabulary from the FULL weeks 1-2 corpus, then
#     the features (this vocabulary is the frozen one; the Oct-18 dev vocab
#     is superseded)
$PY analysis/features.py --build-vocab

# 1c. Confirm the calibration-slice policy on the complete corpus
$PY analysis/calib_check.py --calib-rule last-per-cell
#   -> expect PASS: every stratum >= 40 benign calibration points.
#   -> record the printed "freeze string: --calib-rule ids:..." - that exact
#      id list is used for every test-week run (see the warning in §4).
```

## 2. A5 full-corpus condition runs (tag `w12`)

One run per condition, all with `--save-scores` (calibration rule = the
harness default `last-per-cell`, as confirmed in §1c):

```bash
for spec in "static global rf" "static stratum rf" "all global xgb" \
            "all stratum xgb" "static global xgb" "static global iforest"; do
  set -- $spec
  $PY analysis/baseline.py --features "$1" --threshold "$2" --learner "$3" \
      --save-scores --tag w12
done
```

**Freeze gates (new, 2026-10-20) — run after the six condition runs and
require exit 0 before the A6 freeze.** G1 is the generalization gate (the
session-fingerprint signature), G2 the per-stratum calibration-stability gate;
both come from the mock examiner's review (X3, X5) and both are recorded in
`docs/a5-a6-runsheet.md` §2.1.

```bash
$PY analysis/feature_admission.py --day 2026-10-17 --day 2026-10-18 ... \
    --split train --folds 5 --learner xgb        # exit 0 required
$PY analysis/freeze_gates.py \
    --reports analysis/out/C1-w12.report.json analysis/out/C2-w12.report.json \
              analysis/out/C3-w12.report.json analysis/out/C4-w12.report.json \
              analysis/out/C5-w12.report.json \
    --scores  analysis/out/scores-C1-w12.ndjson.gz \
              analysis/out/scores-C4-w12.ndjson.gz \
    --json analysis/out/a5-gates.json             # exit 0 required
```

A failure at either gate is a method decision for the supervisor — escalate,
do not pass it silently.

Paired evaluations (dev-flagged: no test split exists yet — these are
verification/sizing reports, not results):

```bash
$PY analysis/evaluate.py --base analysis/out/scores-C1-w12.ndjson.gz \
    --treat analysis/out/scores-C4-w12.ndjson.gz --split calib --name C4-vs-C1-w12
# secondary pairs (C2 / C3 / C5 / IF vs C1): same syntax
```

## 3. A6 — freeze

```bash
$PY analysis/freeze_manifest.py \
    --reports analysis/out/C1-w12.report.json analysis/out/C2-w12.report.json \
              analysis/out/C3-w12.report.json analysis/out/C4-w12.report.json \
              analysis/out/C5-w12.report.json analysis/out/IF-w12.report.json \
    --calib-ids <id,id,...>   `# from §1c (calib_check output)` \
    --raw \
    --out docs/analysis-code.sha256
```

The manifest records: sha256 of every `analysis/*.py`, `requirements.txt`,
the frozen `features.vocab.json`, the six run reports + their score exports
(embedded hashes cross-checked — mismatch aborts), `data/raw/*/manifest.json`,
plus the calibration rule, the frozen session ids, and the learner params as
comments. Verify at any time from the repo root:

```bash
grep -v '^#' docs/analysis-code.sha256 | sha256sum -c -
```

**After this step the analysis code and vocabulary are frozen.** Any later
change is a post-freeze change: log it in `docs/pre-registration.md` §10
(exploratory if it touches the primary endpoint).

## 4. Test week — post-freeze scoring (tag `test`)

After rows 31–45 have run and their raw pulls exist:

```bash
# 4a. Steps 1-3 - NO --build-vocab: the frozen vocabulary is used as-is
$PY analysis/parser.py
$PY analysis/dataset.py
$PY analysis/features.py

# 4b. Freeze check FIRST - code and frozen files must match the manifest
grep -v '^#' docs/analysis-code.sha256 | sha256sum -c -

# 4c. Materialize the session rules
#     calib: the frozen ids from the manifest
#     test : the 15 official W3 sessions (#31..#45, QC-passed) - take their
#            session_ids from labels/collections.jsonl (note prefix
#            "official collection W3")
$PY analysis/calib_check.py --calib-rule ids:<frozen calib ids> \
    --test-rule ids:<15 test session ids>
#   -> sanity: calibration benign counts unchanged; test split = exactly the
#      15 sessions; nothing missing

# 4d. Six condition runs (same flags as §2) + pinned rules + tag `test`:
#     ... --calib-rule ids:<frozen calib ids> --test-rule ids:<15 test ids> \
#         --save-scores --tag test

# 4e. Primary + secondary evaluations on the test split
$PY analysis/evaluate.py --base analysis/out/scores-C1-test.ndjson.gz \
    --treat analysis/out/scores-C4-test.ndjson.gz --split test --name C4-vs-C1-test
#    C2 / C3 / C5 / IF vs C1: same syntax
```

**Warning (leakage).** Never re-apply `--calib-rule last-per-cell` at test
time: `select_splits` reserves calibration from *all* included sessions, so
on the weeks 1–3 corpus it could pick test-week sessions into calibration
(contaminating thresholds and shrinking the test stream). The frozen id list
pins calibration exactly; `last-per-cell` is only the *policy* that
materialized it at A5.

**Integrity spot-check (4d → 4e).** For the `test` runs, every weeks 1–2 day
in `report["inputs"]["days"]` must carry the same sha256 as in the `w12`
reports (the features for old days must be byte-identical); the `test`
reports gain only the new days. Any mismatch = post-freeze change → §10 log
before scoring.

## 5. Records

- Reports: `analysis/out/<cond>-<tag>.report.json` (+ `scores-*.ndjson.gz`)
- Stats: `analysis/out/stats-<name>.report.json`
- Freeze: `docs/analysis-code.sha256` (generated in §3, verified in §4b)
- Deviations: `docs/pre-registration.md` §10 + `docs/remaining-work.md` note
