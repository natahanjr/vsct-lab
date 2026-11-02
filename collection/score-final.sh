#!/usr/bin/env bash
# One-shot VSCT final Linux-only confirmatory scoring.
# Guards: 9/9 preflight, A6 manifest, frozen calibration ids, pinned test ids.
set -euo pipefail

cd "$(dirname "$0")/.."
PY="$HOME/.venvs/vsct-analysis/bin/python"

CALIB="20261021T173151-low-ep2-t1548_003,20261021T174923-low-ep2-t1068,20261022T173006-low-ep1-t1078,20261023T173005-medium-ep2-t1548_003,20261023T174737-medium-ep2-t1068,20261024T214308-medium-ep1-t1078,20261025T210059-high-ep2-t1548_003,20261025T211834-high-ep2-t1068,20261027T031214-high-ep1-t1078"

mkdir -p /tmp/opencode

echo "== 1/5 preflight =="
python3 collection/preflight-test.py | tee /tmp/opencode/preflight.out
TEST_IDS="$(cat /tmp/opencode/test-ids.txt)"
if [ -z "$TEST_IDS" ]; then
  echo "FATAL: empty test id list" >&2
  exit 1
fi

echo "== 2/5 A6 manifest =="
"$PY" collection/verify-manifest.py | tee /tmp/opencode/manifest.out

echo "== 3/5 calibration/test split check =="
"$PY" analysis/calib_check.py --linux-only \
  --calib-rule "ids:$CALIB" \
  --test-rule "ids:$TEST_IDS" | tee /tmp/opencode/calib-check.out

echo "== 4/5 confirmatory C1/C2 runs (linux-test) =="
"$PY" analysis/baseline.py --linux-only --features static --threshold global \
  --learner rf --calib-rule "ids:$CALIB" --test-rule "ids:$TEST_IDS" \
  --save-scores --tag linux-test
"$PY" analysis/baseline.py --linux-only --features all --threshold stratum \
  --learner rf --calib-rule "ids:$CALIB" --test-rule "ids:$TEST_IDS" \
  --save-scores --tag linux-test-temporal

echo "== 5/5 primary + matched secondary (static C2) =="
"$PY" analysis/evaluate.py \
  --base analysis/out/scores-C1-linux-test.ndjson.gz \
  --treat analysis/out/scores-C2-linux-test.ndjson.gz \
  --split test --primary-population rule-surfaced --budget aggregate \
  --name C2-vs-C1-linux-test | tee /tmp/opencode/eval-primary.out
"$PY" analysis/evaluate.py \
  --base analysis/out/scores-C1-linux-test.ndjson.gz \
  --treat analysis/out/scores-C2-linux-test.ndjson.gz \
  --split test --primary-population rule-surfaced --budget matched \
  --name C2-vs-C1-linux-test-matched | tee /tmp/opencode/eval-matched.out

echo "== 5/5b primary + matched secondary (temporal C2, exploratory) =="
# ('all','stratum','rf') is off-protocol, so baseline.py labels it "X".
TEMPORAL_SCORES="analysis/out/scores-C2-linux-test-temporal.ndjson.gz"
if [ ! -f "$TEMPORAL_SCORES" ]; then
  TEMPORAL_SCORES="analysis/out/scores-X-linux-test-temporal.ndjson.gz"
fi
"$PY" analysis/evaluate.py \
  --base analysis/out/scores-C1-linux-test.ndjson.gz \
  --treat "$TEMPORAL_SCORES" \
  --split test --primary-population rule-surfaced --budget aggregate \
  --name C2-temporal-vs-C1 | tee /tmp/opencode/eval-temporal.out
"$PY" analysis/evaluate.py \
  --base analysis/out/scores-C1-linux-test.ndjson.gz \
  --treat "$TEMPORAL_SCORES" \
  --split test --primary-population rule-surfaced --budget matched \
  --name C2-temporal-vs-C1-matched | tee /tmp/opencode/eval-temporal-matched.out

echo
echo "DONE: reports in analysis/out/stats-*-vs-C1-linux-test*.report.json"
