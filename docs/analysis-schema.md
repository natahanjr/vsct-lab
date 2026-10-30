# Analysis — canonical event schema (Step 1)

**Status:** v1 (2026-10-18). Part of the analysis pipeline that will be frozen
and hashed (`docs/analysis-code.sha256`) before session #31 (test week).
Contract for pipeline Steps 1–5 as built; feature definitions live in the
pipeline code (per pre-registration §5). Later steps append their sections.

## Source

Frozen raw archives pulled by `pull-archives.py`:

```
data/raw/<YYYY-MM-DD>/archives.ndjson.gz   (immutable; never edited)
```

Each line is an Elasticsearch export of one `wazuh-archives-*` document:

```json
{"_id": "<export id>", "doc": { ...wazuh archive fields... }}
```

The actual Wazuh fields live under `doc`. `parser.py` reads this format and
emits canonical events; the raw files stay untouched.

## Inclusion policy (machine-checkable)

1. **Endpoints only** — `doc.agent.name ∈ {ubuntu-ep-1, ubuntu-ep-2, win-ep-1}`.
   Manager/internal docs (`wazuh.manager`, etc.) are counted and dropped
   (rationale: pre-registration §2 — "an archived telemetry document **from a
   lab endpoint**").
2. **Dedupe by `_id`** — first occurrence wins; duplicates counted (0 observed
   as of 2026-10-18; guard is for restart/pull robustness).
3. **Order** — input (export) order preserved.
4. Session-level exclusions (rehearsal / QC-fail sessions) are **not** applied
   here; they belong to the dataset stage (`analysis/dataset.py`), which drops
   an excluded session's executions **and** its session window
   (`docs/collection-plan.md` §Exclusions).

## Canonical record (one JSON object per line, gzip-compressed)

| Field | Type | Notes |
|---|---|---|
| `doc_id` | str | export `_id`; unique key of the event |
| `ts` | str \| null | ingestion time `doc.@timestamp` (ISO-8601 ms, UTC, `Z`) — **primary time key** for windows/strata (skew absorbed by label padding, pre-registration §2) |
| `ts_epoch_ms` | int \| null | `ts` as epoch milliseconds (null if unparsable; counted in report) |
| `ts_src` | str \| null | best-effort **source** event time: Windows `data.win.system.systemTime` (truncated to µs); Linux audit epoch from `full_log` `msg=audit(<epoch>:…)`. Not a key — diagnostic/skew only |
| `agent` | str | endpoint name |
| `agent_id` | str \| null | Wazuh agent id (`001`…) |
| `platform` | str | `linux` \| `windows` |
| `decoder` | str \| null | `doc.decoder.name` (e.g. `auditd`, `windows_eventchannel`, `sudo`, `pam`) |
| `location` | str \| null | log source (`/var/log/audit/audit.log`, `EventChannel`, …) |
| `rule_id` | str \| null | `doc.rule.id` (string form) |
| `rule_level` | int \| null | `doc.rule.level` |
| `rule_groups` | list[str] \| null | `doc.rule.groups` |
| `rule_description` | str \| null | `doc.rule.description` |
| `full_log` | str | raw line as archived (used for verification/marker checks) |
| `data` | obj \| null | raw `doc.data` as archived — audit fields at `data.audit.*`; Windows fields at `data.win.eventdata.*` (camelCase keys) / `data.win.system.*` |

`rule` is absent for many low-level events (predecoder/decoder-only docs); all
rule fields are therefore nullable. `data` is kept lossless; per-feature
extraction happens downstream.

## Output

```
analysis/out/events-<day>.ndjson.gz      # canonical events (deterministic)
analysis/out/events-<day>.report.json    # counts + input/output SHA-256
```

Determinism: gzip `mtime=0`, sorted JSON keys, stable separators → identical
bytes on re-run for identical input. The report's `output_sha256` is the hash
to quote in bookkeeping.

## Reconciliation contract

For every day:

```
raw_lines = kept + skipped_non_endpoint + duplicates + malformed
```

`parser.py` aborts if the identity fails; `report.json` records every term,
plus per-agent/platform breakdowns and `missing_timestamp` count.

## Step 2 — labeled dataset (`analysis/dataset.py`)

Inputs: canonical events (Step 1) + `labels/collections.jsonl` (sessions),
`labels/executions.jsonl` (executions; `labels/fixups.jsonl` applied at load
when present) and `labels/exclusions.jsonl` (**canonical** exclusion list;
machine-enforced since `step2-v2`, 2026-10-20).

**Included session rule** (machine-checkable, `collection-plan.md`): note
starts with `official collection` **and** `qc.stratum_ok == true` **and** no
`phase=rehearsal` **and** the session id is not listed in
`labels/exclusions.jsonl`. The file is authoritative for machine inclusion:
rows #9/#10 were QC-ok but had zero archived evidence and are excluded by id.
Entries with no collections record (the aborted row-11 attempt) are reported
as `exclusions_file_no_record`; they cannot be dropped from a stream with no
session record and are not audit failures. All other sessions' windows are
dropped **with a guard** (`[start − 10 s, end + 180 s]`) so excluded sessions
cannot leak events into benign pools. The same `load_sessions()` rule is used
by `baseline.py` and `calib_check.py`, so the exclusion also applies to the
split/calibration stages.

**Classification priority per event:**

1. `pre_collection` — ts before the first included session start
   (pre-registration §3: pre-M4 calibration / pre-approval smokes excluded).
2. `malicious` — ts inside `[t0 − 10 s, t1 + 30 s]` of an included,
   `capture_verified` execution (same geometry as `collection/verify-day.py`);
   annotated `exec_ids`, `techniques`, `session_id`, `week`.
3. `excluded_session` — inside a non-included session's guarded window.
4. `benign` — everything else after collection start (attributed to its
   included session when inside one).

**Volume stratum**: trailing 5-minute rate of the event's own endpoint,
`count(ts ∈ (ts − 300 s, ts]) / 300` — literal reading of pre-registration §2
("measured, not requested"): **all archived events count, including the
attack's own churn**. Bands: low < 2, moderate 2–50, high ≥ 50 eps. Rates are
seeded across day boundaries from the previous day's last 5 minutes (exact,
deterministic; same-millisecond ties counted exactly).

**Fields added per record**: `status`, `stratum`, `eps_5m`, `exec_ids`,
`techniques`, `session_id`, `week`, `dual_audit` (Linux dual-ingest flag,
secondary sensitivity analyses only).

**Outputs**: `dataset-<day>.ndjson.gz` + `.report.json` per day and
`dataset.summary.json` (global accounting incl. per-execution event counts,
zero-event executions, label-input hashes incl. `exclusions_sha256`). Counts
identity `sum(counts) == events_in` is enforced (abort otherwise).

**Machine-audit fields** (`dataset.summary.json`): `exclusions_file_only`
(must be empty — listed sessions with a record that were not dropped),
`exclusions_file_no_record` (listed ids with no collections record; e.g., the
aborted row-11 attempt), `machine_only_vs_file` (sessions excluded by another
rule but absent from the human-audit list), and per-day
`audit_malicious_in_excluded_window` (must be 0).

**Validation (2026-10-18 build)**: 7 included sessions, 31 included
executions, **0 zero-event executions**; Oct 18: 18,698 malicious
(2,228 low / 16,470 moderate), 53,124 benign, 6,777 excluded-session, 2,132
pre-collection, 0 no-ts; Oct 17 fully pre-collection (252,695 events; the
2,132 pre-collection events on Oct 18 are the idle 00:00–02:39Z stretch
before session W1 #1). Label spot-check: all marker-bearing events of a t1068
execution fall inside its labeled window (verifier's query modes reconciled
against ours).

**Validation (2026-10-20, `step2-v2` partial corpus)**: exclusion hook
verified — `exclusions_file_only = []`; #9/#10 absent from
`included_sessions`; `exclusions_file_no_record =
["20261020T003002-high-ep1-t1078"]` (the aborted attempt has no session
record); Oct 17–18 event files are byte-identical to the previous build. The
22 zero-event executions belong to rows collected on Oct 19–20, which are not
parsed in this partial corpus; A5 resolves them with the full weeks 1–2
rebuild.

## Step 3 — features (`analysis/features.py`)

Inputs: labeled dataset days (Step 2). Outputs: `features-<day>.ndjson.gz` +
`.report.json`; a shared `features.vocab.json` (built with `--build-vocab`
from the available dataset days; at freeze it is rebuilt from weeks 1–2
training days only, A5 in `remaining-work.md`).

Per event, a **sparse** feature dict with two namespaces:

- `static.*` — replication-compatible snapshot features: rule level, rule
  presence, rule groups/ids, decoder, location, user (resolved), audit type,
  Windows event id, action flags (execve / sudo-cmd / auth / failed-auth /
  privileged / web / syscheck / root-actor), log length, agent one-hot.
- `temp.*` — temporal/behavioral features: per-entity 60 s event count,
  EWMA deviation z-scores (volume, gap), bounded behavioral sequences
  (sudo → exec → sensitive-file pattern buckets `SE`/`EF`/`SF`/`SEF` plus
  token counts), source/group family counts, and a coarse four-level UTC
  day-part (`night` / `morning` / `afternoon` / `evening`).

**Feature-resolution restriction (step3-v2, 2026-10-20).** Every collection
session occupies a narrow, non-overlapping time window, so a feature that
resolves time at *sub-session* resolution identifies the **session** rather
than the behaviour. step3-v1 carried a continuous hour-of-day encoding
(`temp.hour_sin` / `temp.hour_cos`) with millisecond resolution; a session-
grouped screen on the week-1 dev corpus measured that this feature alone
produced a perfect training fit with no transfer:

| feature set | train FNR | held-out FNR | gap |
|---|---|---|---|
| `static.*` + `temp.hour_*` | 0.0000 | 0.8836 | **+0.8836** |
| `static.*` only | 0.7943 | 0.8827 | +0.0884 |
| `static.*` + all other `temp.*` | 0.7460 | **0.8384** | +0.0924 |

The feature was therefore **removed** and replaced by the coarse day-part
category, which keeps the legitimate time-of-day context and cannot resolve a
single session. This is recorded in the pre-registration §10 log (entry 3)
and in the thesis deviation table. `analysis/feature_admission.py` is the
standing guard: every candidate feature group is screened with a
**session-grouped** protocol, a group is admitted only if it improves
*held-out* FNR, and the tool exits non-zero if a rejected group is still
active in the feature set.

Categorical vocabularies are capped (top-N by frequency, tie-broken by
name); unseen values map to `other`. Keys are emitted only when active
(flag features emit explicit `0.0`). Feature space at the 2026-10-20 vocab
(`FEATURES_VERSION = "step3-v2"`): 156 keys (121 static + 35 temp). Output is
deterministic (sorted JSON keys, fixed separators, gzip `mtime=0`).

Validation (2026-10-18 build): Oct 17 = 252,695 events; Oct 18 = 80,731;
vocab from 71,822 events across both days; peak RSS 77 MB; byte-identical
re-run verified. (Re-validated on the step3-v2 feature space 2026-10-20.)

## Step 4 — condition harness (`analysis/baseline.py`)

Train → calibrate → score harness for the five pre-registered conditions
plus the comparator (pre-registration §4–§8):

| condition | flags |
|---|---|
| C1 (baseline) | `--features static --threshold global --learner rf` |
| C2 | `--features static --threshold stratum --learner rf` |
| C3 | `--features all --threshold global --learner xgb` |
| C4 (proposed) | `--features all --threshold stratum --learner xgb` |
| C5 | `--features static --threshold global --learner xgb` |
| IF comparator | `--features static --threshold global --learner iforest` |

**Splits** (pre-registration §7) are session-level and disjoint: the
calibration slice is reserved first, then test, then all remaining included
sessions = training. `--calib-rule` / `--test-rule` accept `ids:<…>`,
`all`, or `last-per-cell` (default cell fields: technique, regime, agent —
the last session of each cell with ≥ 2 sessions goes to calibration;
singleton cells stay in training; while no cell has filled yet, a printed
fallback keeps the last session per regime). The confirmatory
calibration-slice rule is frozen before the test week.

**Thresholds** (pre-registration §6) are finite-sample split-conformal on
*benign* calibration scores: `t` = the ⌈(n+1)(1−τ)⌉-th smallest score,
τ = 5 % (`--tau`), alert iff `score > t` (strict). `global` pools all
strata; `stratum` (Mondrian) computes per-stratum thresholds and shrinks a
stratum with < N_min = 40 benign calibration points to the pooled
threshold (flagged in the report). Measurement characteristic: strict `>`
plus tie-heavy learner scores means the k-th order statistic can sit
inside an exact tie block; the achieved FP rate can then be *below* τ
(conservative side of the ceiling) — reported per run, noted for the
thesis limitations.

*The benign-only reading is the pre-test-week clarification recorded in
pre-registration §10 (2026-10-18): the §6 ceiling is a benign-event claim,
and pooled-class calibration would exceed it on benign events exactly when
the malicious alert rate at the threshold is below τ.*

**Event scope and metrics** (§2, §8): events inside included sessions with
`status ∈ {benign, malicious}` only; unit = event. ML-layer FNR = fraction
of malicious events not alerted; FP rate = fraction of benign events
alerted; both overall and per volume stratum, FNR also per technique;
counts, thresholds, applied parameters and per-day input hashes in the
report. Reports: `analysis/out/<condition>-<tag>.report.json`
(`"dev": true` until a test split is configured — dev reports are harness
checks, not results).

**Idle-benign scope (frozen decision, 2026-10-18).** Benign events *outside*
included session windows (idle periods, pre-session stretches) stay out of the
corpus, splits and FP evaluation. Rationale: §3 defines the corpus as all
attack-bearing windows + stratified benign *samples* (not all archived benign
traffic), and §7's test stream is "the final collection week, all sessions" —
idle windows are neither sampled nor QC'd, and folding them in would silently
extend the protocol to a different collection regime. The primary endpoint
(low-stratum malicious FNR) is unaffected by benign scope, so no §10 entry.
Limitation material (D2): reported FP rates generalize to in-session benign
traffic; a deployment-scope FP estimate over idle periods would need its own
sampling design (future work).

**Learner parameters** (frozen at the code freeze; single source of truth
in the module): RF 300 trees seed 42; XGBoost 300 rounds, depth 6, lr 0.1,
0.8 row/col subsample, `hist`; IsolationForest 300 trees seed 42, fitted
on benign training events (score = −`score_samples`). No resampling;
imbalance retained (§3). RF/IF run single-threaded (`n_jobs=1`) so score
exports are byte-identical across re-runs; XGBoost `hist` is
thread-deterministic and keeps `n_jobs=-1` — both verified by re-running
(e.g. C4 export sha `c28d938d…` reproduced identically; RF at `n_jobs=-1`
differed at machine epsilon, max 2.2e-16, decisions identical).

**Dev validation (2026-10-18, week-1 partial corpus)**: all six runs execute
end-to-end in ~30–60 s (46,814 train / 23,137 calibration events; C1
calibration FP = 5.0 % exactly; the train–calibration gap reflects expected
learner overfit on the tiny dev corpus). Environment:
`~/.venvs/vsct-analysis`, pinned in `analysis/requirements.txt`.

## Step 5 — paired evaluation (`analysis/evaluate.py`)

Loads two per-event score exports (from `analysis/baseline.py --save-scores`
→ `analysis/out/scores-<cond>-<tag>.ndjson.gz`; fields: doc_id, split, y,
stratum, tech, agent, session_id, **exec_id**, **rule_level**, score, alert)
and evaluates a base/treat pair on the **identical event stream**
(pre-registration §8, as amended by the §10 entries of 2026-10-20 and entry 8
of 2026-10-30; the final 26-Oct proposal is authoritative):

- **Primary endpoint** — Δ = 1 − FNR_C2(low) / FNR_C1(low) on the
  **rule-surfaced ML-layer** population (`--primary-population
  rule-surfaced`, the default; malicious events with `rule_level > 0`), read
  at the **aggregate-budget** operating point (`--budget aggregate`, the
  default) — each arm at the operating point it was calibrated to (VSCT at
  the per-stratum conformal thresholds, the baseline at the global 5 %
  aggregate threshold). The all-event/end-to-end rate (`--primary-population
  all`) remains a mandatory secondary. Significance: one-sided exact McNemar
  test on discordant pairs (b = base misses & treat detects; c = treat misses
  & base detects; `scipy.stats.binomtest`, alternative `greater`) + 95 %
  event-level bootstrap CI (percentile, B = 2,000, seed 42).
- **Per-stratum-matched reading** (`--budget matched`) — **mandatory
  co-reported secondary**, always computed; never selected on test-week
  outcomes. The global-threshold baseline is re-derived at the single global
  threshold that honours the per-stratum FP ceiling in every stratum (max over
  strata of the §6 conformal thresholds, computed from the **calibration
  split's benign events only**, so no test-stream tuning enters), which places
  both arms under the same per-stratum FP guarantee — the like-for-like
  comparison of the two thresholding strategies.
- **Verdict** (§8 constants, not CLI-adjustable): success when Δ ≥ 50 % and
  p < 0.05; partial when 25 % ≤ Δ < 50 % and p < 0.05; otherwise not
  achieved.
- **Secondary** — per-stratum Δ/FNR/FP with bootstrap CIs **under both budget
  readings**, per-technique Δ + p + CI, achieved FP vs the τ = 5 % ceiling
  (coverage, deviation) for every condition including the budget-matched
  baseline, the FPBC allocation profile (below), precision/recall/F1 and
  PR-AUC per condition (both all-event and rule-surfaced/ML-layer), the
  all-event/end-to-end FNR, and execution-level views for both the primary
  population and the full end-to-end/rule-surfaced populations.
- **FPBC allocation profile** (`fp[<cond>]["allocation"]`) — reporting-only
  concentration view of the achieved benign false positives (thesis §3.8;
  pre-registration §10 entry 6): per-stratum FP counts (`fp_counts`),
  allocation shares (`shares`, a_s = FP_s / Σ_j FP_j), concentration ratio
  `C` = max_s (FPR_s / τ_FP) with τ_FP = 5 %, and `worst_stratum`. Reported
  for the baseline under both budget readings and for the treatment (the
  treatment's operating points are identical under both by construction).
- **Execution-level secondary** (`execution_level`) — an execution counts as
  detected when ≥ 1 of its malicious events is alerted; paired exact McNemar
  on the execution-level outcomes + 95 % bootstrap CI on Δ.
- **Cluster-robust CI** (`cluster_robust_primary`) — the primary Δ with an
  **execution-clustered** bootstrap (whole executions resampled), because
  events within an execution are not independent and the event-level interval
  alone understates the uncertainty.
- **End-to-end vs ML-layer** (`end_to_end`) — rule-stage misses (malicious
  events on which Wazuh's own rules never fired, `rule_level == 0`, which no
  ML layer can recover) versus ML-layer false negatives (malicious events the
  rules surfaced but the scoring layer suppressed), and the end-to-end FNR of
  each arm. Also carries `execution_level_end_to_end` and
  `execution_level_ml_layer`, because the final proposal §3.8 measures both
  rates at event and execution level.
- **Alert volume** (`alert_volume`) — alerts raised by each arm against the
  rule-based Wazuh alert count (`rule_level > 0`), the analyst-burden proxy.

**Pairing**: exports list events in deterministic split/collection order, so
streams pair positionally after a doc_id-by-doc_id verification; a doc_id
join with reported unmatched counts is the fallback when the orders differ.
Label/stratum mismatches abort; technique mismatches are counted. Condition
names come from the export filenames (`scores-<cond>-…`).

Reports: `analysis/out/stats-<treat>-vs-<base>-<split>.report.json`
(`"dev": true` off the test split — mechanics checks, not results).

Dev validation (2026-10-18): C4 vs C1 on the week-1 calibration slice —
23,137 paired events, positional pairing, C4 low FNR 0.960 vs C1 0.643
(Δ = −0.494; expected on the tiny dev corpus — RF/XGB overfit), achieved FP
5.0 % both; numbers reconcile with the C1/C4 dev reports. The doc_id-join
fallback was verified with a deliberately shuffled export (identical
metrics).

**Re-validated 2026-10-20 on the step3-v2 feature space.** The −0.494 figure
above is the *aggregate-budget* reading and is retained in the report as
`by_stratum`; the per-stratum-matched reading of the same run gives
C1 low FNR **1.0000** at 0.2 % achieved low-stratum FP versus C4 low FNR
0.9598 at 4.9 % — i.e. at equal per-stratum false-positive cost the global
threshold misses **every** low-volume malicious event, while the global
threshold's apparent advantage in the aggregate reading comes entirely from
placing 49.9 % of its error budget in the low stratum. See the pre-registration
§10 entries of 2026-10-20 for the amendment and its rationale.

*2026-10-24 — FPBC allocation profile added (reporting-only; pre-registration
§10 entry 6).* Every `fp` condition entry now carries `allocation` (counts,
shares, `C`, worst stratum). Smoke on the `fixv2` step3-v2 development pair
reproduces its 2026-10-20 report exactly (Δ = −0.4688, b = 3, c = 78) and
yields **C1 C = 9.98** (worst: low; 80.7 % of the baseline's false positives
in the low stratum — the concentration view of the 49.9 % finding above),
**C1@matched-budget C = 0.04**, and **C4 C = 1.00** (worst: moderate).
(The −0.494 / 0.9598 figures above are from the earlier verify-export set;
`fixv2` is the distinct step3-v2 set — both legitimate runs on the same
week-1 slice.)

*2026-10-30 — final-proposal alignment and Linux-only C1/C2 harness check.*
The evaluator now defaults to `--primary-population rule-surfaced` and reads
the primary on **C2 vs C1** (final 26-Oct proposal §3.8; pre-reg §10 entry
8). A Linux-only C1/C2 pair was run on weeks 1–2 with the 9-session Linux
subset of the A5 calibration IDs (`C1-linux-w12`, `C2-linux-w12`). On the
**calibration slice** (dev mechanics only, not a test result):
rule-surfaced low-volume n = 74, C1 FNR 0.514 → C2 FNR 0.392, Δ = 0.237,
one-sided McNemar p = 0.0020, verdict `not_achieved` (below the 25 %
partial threshold); achieved FP C1 0.041 / C2 0.043; end-to-end and
execution-level views are emitted as secondaries. The test-week stream has
not been scored. This check validates the flags/report keys; it is **not**
a confirmatory result.

*2026-10-30 — execution-level secondary fix.* A pre-scoring review found
that `execution_level()` inverted the execution-level miss definition (it
counted an execution as missed when **no** malicious event was missed). The
fix defines an execution as missed iff **all** its malicious events are
missed (detected iff ≥1 is alerted), matching the docstring and final
proposal §3.8. The dev calibration-slice report
`stats-C2-vs-C1-linux-w12-calib-fixexec.report.json` re-runs the check with
the corrected code: event-level primary unchanged (Δ = 0.237, p = 0.0020),
execution-level FNR 0.000 → 0.000 (n = 14). Recorded as pre-reg §10 entry 9;
the A6 manifest is regenerated before scoring. The event-level primary was
never affected.

## Data notes (observed, 2026-10-18)

- **Linux audit dual ingest.** Kernel audit records arrive via two paths:
  `/var/log/audit/audit.log` (decoder `auditd`, format
  `type=… msg=audit(<epoch>:<id>)`) and `journald` (journald audit transport
  format, misdecoded as `solaris_bsm`). Matching on `(audit-type, pid, ses)`
  shows ~95.8 % of the Oct 18 journald events have an audit.log counterpart
  (17,324 matched pairs). Per pre-registration §2 the unit of analysis is the
  **archived document**, so both copies are kept and counted as separate
  events (detection-layer reality). The dataset stage may derive an internal
  duplicate flag for sensitivity analyses (secondary reporting only — never
  used to alter the primary stream).
- **Windows** events have a single source (`EventChannel`).
- **`ts_src` coverage** is partial by construction (27.4 % on Oct 18):
  Windows `system.systemTime`, audit.log epoch; journald lines carry no epoch.
- **Decoder anomalies** are preserved as observed (e.g. journald audit lines
  decoded as `solaris_bsm`, many journald docs with no decoder). Downstream
  features consume decoder/location as-is.
- **Trailing-rate behavior (measured, not requested).** Because the event
  stratum is the *measured* trailing rate: (a) medium sessions show a
  low-stratum lead-in ramp (~first 26 s) and ramp-classified early attack
  windows (≈6–10 eps at +90 s, steady ≈23 eps after ~5 min); (b) the Windows
  low-session execution's own ~400-event churn partially self-elevates the
  local rate — the first moderate event appears at +29 s of the window as the
  trailing rate crosses 2.0 eps (249 low / 146 moderate of 395 window events).
  Both are faithful to §2, identical for every condition (paired design), and
  reported as measurement characteristics (thesis limitations material).
- **Dual-ingest flag scope.** `dual_audit` is signature-based within a single
  day; journald records without a `type/pid/ses` signature and pairs split
  across midnight are not flagged (rare; secondary analysis only).

## Change policy

After freeze, any change to this parser or schema is a post-freeze change and
is logged in `docs/pre-registration.md` §10 (exploratory if it touches the
primary endpoint).

## Run

```bash
python3 analysis/parser.py                    # all days under data/raw/
python3 analysis/parser.py --day 2026-10-18   # single day
python3 analysis/dataset.py                   # labeled days (all)
python3 analysis/features.py                  # features for all dataset days
python3 analysis/features.py --build-vocab    # rebuild vocab first
# Final-proposal confirmatory path: Linux only, C1 vs C2, rule-surfaced
~/.venvs/vsct-analysis/bin/python analysis/baseline.py --linux-only \
    --features static --threshold global --learner rf \
    --calib-rule ids:<9 Linux A5 ids> --test-rule ids:<9 Linux test session ids> \
    --save-scores --tag linux-test
~/.venvs/vsct-analysis/bin/python analysis/baseline.py --linux-only \
    --features static --threshold stratum --learner rf \
    --calib-rule ids:<9 Linux A5 ids> --test-rule ids:<9 Linux test session ids> \
    --save-scores --tag linux-test
~/.venvs/vsct-analysis/bin/python analysis/evaluate.py \
    --base analysis/out/scores-C1-linux-test.ndjson.gz \
    --treat analysis/out/scores-C2-linux-test.ndjson.gz --split test \
    --primary-population rule-surfaced --budget aggregate
# Optional/exploratory temporal extension (C4 vs C1):
~/.venvs/vsct-analysis/bin/python analysis/baseline.py --linux-only \
    --features all --threshold stratum --learner xgb \
    --calib-rule ids:<9 Linux A5 ids> --test-rule ids:<9 Linux test session ids> \
    --save-scores --tag linux-test
```

The learner/calibration/evaluation runs (Steps 4–5) use the pinned venv
(`analysis/requirements.txt`); Steps 1–3 are stdlib-only.

The official A5 regeneration, A6 freeze, and post-freeze test-week recipe
(exact commands, tags, and hash steps — incl. pinning the calibration slice
with `ids:`) is `docs/run-recipe.md`; the A6 freeze record is
`docs/analysis-code.sha256`, produced by `analysis/freeze_manifest.py`
(calibration adequacy: `analysis/calib_check.py`).
