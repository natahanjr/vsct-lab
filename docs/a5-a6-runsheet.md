# A5/A6 run sheet — freeze window and test week

**Status:** operational checklist v0.2 — 2026-10-21 09:00 EAT.
**Commands:** `docs/run-recipe.md` is authoritative for the exact analysis
commands; this sheet adds the timeline, the row-30 early-run steps, the gates,
and the decision points. Nothing here is confirmatory until the A6 freeze.

**Timeline correction.** The tracker's "A5 ~ Oct 25" / "A6 ~ Oct 26" is stale.
The host is now on **Africa/Addis_Ababa (EAT, UTC+3)**, so cron fires at
**20:30 EAT** (guard 20:15 EAT), not 03:30 EAT. Rows 14–15 were caught up
on **Wed 21 Oct 08:58–09:34 EAT** (QC 1.76/1.48; evidence verified); with
that catch-up and 2 rows/night:

- batch #13 runs rows 28–29 on **Tue 2026-10-27 20:30–21:15 EAT**;
- the A5 window therefore opens **Tue 2026-10-27 ~21:20 EAT**;
- the A6 freeze must finish before the boundary batch on **Wed 2026-10-28
  20:30 EAT** — a ~23-hour window, not three days.

If the 21 Oct catch-up does not complete, every date below shifts +1 day.

---

## 0. Schedule (EAT; assuming no missed batches)

| Batch | When (EAT) | Rows | Note |
|---|---|---|---|
| #6 | Wed 21 Oct 08:58–09:34 | 14–15 | catch-up via official driver (done) |
| #7 | Wed 21 Oct 20:30 | 16–17 | |
| #8 | Thu 22 Oct 20:30 | 18–19 | |
| #9 | Fri 23 Oct 20:30 | 20–21 | |
| #10 | Sat 24 Oct 20:30 | 22–23 | |
| #11 | Sun 25 Oct 20:30 | 24–25 | |
| #12 | Mon 26 Oct 20:30 | 26–27 | |
| #13 | Tue 27 Oct 20:30 | 28–29 | week-2 data through row 29 |
| — | Tue 27 Oct ~21:20 | 30 (manual) | row-30 early run (default; §1) |
| — | Tue 27 Oct 21:30 – Wed 28 Oct 18:00 | — | A5 build, six `w12` runs, A6 freeze |
| #14 | Wed 28 Oct 20:30 | 31–32 | boundary batch; first test rows |
| #15 | Thu 29 Oct 20:30 | 33–34 | |
| #16 | Fri 30 Oct 20:30 | 35–36 | Linux medium (2 rows) |
| #17 | Sat 31 Oct 20:30 | 37–38 | Linux medium + Windows low |
| #18 | Sun 1 Nov 20:30 | 39–40 | Linux high (2 rows) |
| #19 | Mon 2 Nov 20:30 | 41–42 | Linux high + Windows low |
| #20 | Tue 3 Nov 20:30 | 43–44 | Windows only (out of scope) |
| #21 | Wed 4 Nov 20:30 | 45 | Windows only (out of scope) |
| — | Tue 3 Nov ~21:30 or Wed 4 Nov pre-batch | — | **Linux test complete after row 41** — score now (do not wait for Windows rows; disable cron if needed) |

---

## 1. Row-30 decision — default: early manual run (option a)

Row 30 is `W2 win-ep-1 low t1548_002 K=1`. Running it early (after batch #13,
before the A5 build) lets A5 and the freeze see a **complete** weeks 1–2
corpus, and keeps row 30 out of the boundary batch.

### 1.1 Pacing arithmetic (why the schedule is preserved)

After batch #13: `state.json = {runs_done: 13, next_index: 30}`.

- Run row 30 manually, then set `next_index: 31` and **leave `runs_done` at
  13**. The manual session is not a driver run.
- Batch #14 then computes `REMAIN = 45 − 31 + 1 = 15`,
  `LEFT = 21 − 13 = 8`, `N = ceil(15/8) = 2` → rows 31–32.
- #15…#20 carry 2 rows/night (14 rows), #21 carries row 45. Test week still
  ends **Wed 2026-11-04**.
- Do **not** increment `runs_done` for the manual run: `runs_done = 14` would
  make #14 select 3 rows (31–33), an uneven first test night. Both end on
  schedule, but the 2/night cadence is the documented plan.

### 1.2 Preconditions (run immediately after batch #13)

- [ ] Batch #13 log: rows 28–29 `rc=0`; `audit-guard.log status=0`;
  `state.json = {runs_done: 13, next_index: 30}`; raw manifests exist for the
  batch's dates.
- [ ] Rows 28–29 verified (`verify-day.py`), `mark-verified.py` on the runner,
  `sync-labels.sh` (host/runner SHA match).
- [ ] No locks / no run active (`collection/logs/run-*.log` tail; lock test).
- [ ] win-ep-1 ready: `ssh win1 'query user'` shows an **Active** session;
  `collection/audit-guard.sh` exits 0 with `autologon=1 ... wusvc=ok def=ok`.
  (The `win-freeze-wu.ps1` "Access denied" lines for some tasks are a known
  cosmetic quirk; the guard's `wusvc=ok` final state is the gate.)
- [ ] Clock alignment: win1's UTC time is within **60 s** of the host UTC
  (2026-10-21 repair: host RTC UTC + win1 domain `clock offset=utc`). A larger
  skew invalidates window evidence — fix before running.

### 1.3 Run row 30 manually

```bash
cd ~/vsct-lab
timeout 3300 ./collect.py run --endpoint win-ep-1 --regime low \
    --technique t1548_002 --reps 1 --duration 900 \
    --note "official collection W2 #30"

./pull-archives.py
./pull-archives.py --date "$(date -u +%F)"
```

### 1.4 Verify and book-keep

- [ ] Session record in `labels/collections.jsonl` with note exactly
  `official collection W2 #30`; QC low stratum (1.1–1.7 eps),
  `stratum_ok=true`.
- [ ] 1/1 execution `capture_verified`, markers 8/1/3; `verify-day.py --last 1`
  clean; `mark-verified.py` + `sync-labels.sh`.
- [ ] Bump state **without** touching `runs_done`:

```bash
python3 - <<'EOF'
import json
p = "collection/state.json"
s = json.load(open(p))
assert s == {"runs_done": 13, "next_index": 30}, s
s["next_index"] = 31
json.dump(s, open(p, "w"), indent=2); open(p, "a").write("\n")
print(s)
EOF
```

- [ ] Dry-run check (no state change, no sessions started):

```bash
collection/run-day.sh --dry-run   # expect n=2: #31 t1548_003 K=5, #32 t1068 K=5
```

- [ ] Append a CHANGELOG entry (row 30 early manual; `w12` corpus complete;
  state change; no `runs_done` change) and commit the state/labels/logs.

### 1.5 Fallback (option b) and failure handling

- **Option b — freeze through row 29**: if row 30 cannot run early, let the
  boundary batch run rows 30–31 normally. The freeze uses rows 1–29; row 30
  joins **training only** at test time (never calibration); the calibration
  ids are frozen from rows 1–29. Document the difference in the CHANGELOG.
- **Row 30 fails QC**: run a same-night replacement via `collect.py` with
  `--note "official collection W2 replacement for 20261020…"`, list the
  original in `labels/exclusions.jsonl`, and re-verify. Do not start A5 until
  row 30 (or its verified replacement) is in the corpus. If the replacement
  also fails, fall back to option b.
- **win1 unavailable / guard fails**: do not run row 30; fall back to option b
  and document.

---

## 2. A5 — full weeks 1–2 build (Tue night 27 – Wed 28 Oct)

Commands: `docs/run-recipe.md` §1a–§1c and §2. Run order:

```bash
PY=~/.venvs/vsct-analysis/bin/python
$PY analysis/parser.py
$PY analysis/dataset.py
$PY analysis/features.py --build-vocab
$PY analysis/calib_check.py --calib-rule last-per-cell | tee analysis/out/a5-calib.txt
```

### 2.1 Gates (stop if any fails)

- [ ] Parser: identity check green; every raw day present; no missing-timestamp
  anomalies.
- [ ] Dataset `analysis/out/dataset.summary.json`:
  - `exclusions_file_only == []` (machine hook; §B3 close-out 2026-10-20);
  - `exclusions_file_no_record == ["20261020T003002-high-ep1-t1078"]` (the
    aborted row-11 attempt; expected);
  - `zero_event_execs == []` (full corpus; the partial-corpus 22 disappear);
  - `unverified_included_execs == []`;
  - per-day `audit_malicious_in_excluded_window == 0`.
- [ ] QC sanity across rows 1–30: low ≈ 1.1–1.7 eps; medium ≈ 22–24
  (Windows medium ≈ 16.8; T1548.002 low K=1); high ≈ 130+ (a ≈ 67 half-rate
  value signals a missing audit cascade — investigate before freezing).
- [ ] Features: vocabulary rebuilt from the full corpus; no test split in any
  report.
- [ ] **Feature admission screen (new, 2026-10-20 — examiner X3 guard):**
  `analysis/feature_admission.py` must exit **0** on the full weeks 1–2 corpus:
  every candidate feature group either improves *held-out* FNR or has been
  removed from the feature set. The report
  (`analysis/out/feature_admission.json`) goes into the freeze hash set. This
  gate is the structural fix for the step3-v1 session-fingerprint defect
  (continuous hour-of-day), which passed every earlier check because no
  session-grouped validation existed.
- [ ] **Freeze gates (new, 2026-10-20 — examiner X3 + X5):** after the six
  condition runs of §2, run
  `analysis/freeze_gates.py --reports analysis/out/C?-w12.report.json --scores analysis/out/scores-C?-w12.ndjson.gz --json analysis/out/a5-gates.json`
  and require **exit 0**. It enforces two gates:
  - **G1 generalization** — every condition's train→held-out FNR gap ≤ 0.25.
    The step3-v1 signature was train 0.007 vs held-out 0.891 (gap **+0.88**);
    after the feature fix the dev corpus shows **+0.09 … +0.12** for all five
    conditions. A per-stratum gap is gated only when the training and
    held-out splits cover the same `(regime, technique)` cells *and* the
    stratum carries ≥ 200 malicious events on both sides; otherwise it is
    reported but not gated, because a difference in split composition
    confounds generalisation with composition.
  - **G2 calibration stability** — the bootstrap spread (5th–95th percentile
    of the conformal threshold over benign calibration resamples) ≤ 0.25 per
    stratum, so a stratum cannot pass on the point count alone.
  - A failure at either gate is a **method decision for the supervisor**, never
    a silent pass (examiner review, condition 3).
- [ ] `calib_check`: PASS; **≥ 40 benign calibration points per stratum**.
  Save the printed `freeze string: --calib-rule ids:…`; the exact id list is
  used for every test-week run (never re-apply `last-per-cell` at test time).
  - **Rehearsal note (2026-10-20, `docs/a5-rehearsal-20261020.md`):** the rule
    `last-per-cell` puts the *last* session of each `(technique, regime, agent)`
    cell into calibration but **skips singleton cells** (cells with only 1
    session). On the partial corpus (rows 1–13) only the win-low cell had ≥ 2
    members ⇒ `high` stratum got **0** calibration points ⇒ FAIL. On the full
    plan every cell reaches n ≥ 2 (load-bearing rows: low 16/17/18, moderate
    20/21/22/28, **high 24/25/26**) ⇒ expected PASS.
    - Do **not** skip this step; if it FAILs, the decision (pre-freeze code
      change vs. documented pooled-shrinkage rationale) must be made *before*
      the freeze, never during it.
    - Record the per-cell census (which cell contributed which calibration
      session) in the freeze record so the ≥ 40-per-stratum claim is auditable.
    - If any of rows 16–28 is skipped entirely (not merely failed-and-replaced),
      that cell stays a singleton and its stratum loses its calibration session.
- [ ] **Parser identity**: re-run identity only (same raw ⇒ same bytes). Do
  **not** compare against the Oct-18 committed output hashes — the 19 Oct
  catch-up pull superseded the Oct-18 raw archive (81,856 → 99,610 docs), so
  those hashes are stale by construction. The freeze manifest hashes the
  *current* raw + rebuilt outputs.

### 2.2 A5 full-corpus condition runs (tag `w12`)

- [ ] Six runs exactly as `run-recipe.md` §2 (`static global rf`,
  `static stratum rf`, `all global xgb`, `all stratum xgb`,
  `static global xgb`, `static global iforest`), all `--save-scores`.
- [ ] Reports: train/calib only; no `test` split; six `scores-*-w12.ndjson.gz`
  written; embedded day hashes recorded.
- [ ] C4 vs C1 on the `calib` split (mechanics only — **dev-flagged, not
  results**); optionally the C2/C3/C5/IF pairs.

---

## 3. A6 — freeze (Wed 28 Oct)

Target: manifest generated and verified by **18:00 EAT**; hard stop
**20:00 EAT** (30 min before the boundary batch at 20:30).

- [ ] Working tree clean; machine hook, F1 code (if approved), and all docs
  committed.
- [ ] `freeze_manifest.py` per `run-recipe.md` §3, with the six `w12` reports,
  the calib ids from `a5-calib.txt`, and `--raw`:

```bash
$PY analysis/freeze_manifest.py \
    --reports analysis/out/C1-w12.report.json analysis/out/C2-w12.report.json \
              analysis/out/C3-w12.report.json analysis/out/C4-w12.report.json \
              analysis/out/C5-w12.report.json analysis/out/IF-w12.report.json \
    --calib-ids <ids from calib_check, comma-separated> \
    --raw --out docs/analysis-code.sha256
```

- [ ] Verify from `~/vsct-lab`:
  `grep -v '^#' docs/analysis-code.sha256 | sha256sum -c -` → all OK.
- [ ] Confirm the manifest lists `analysis/dataset.py` (hook),
  `analysis/secondaries.py` (if F1 approved), `analysis/evaluate.py`,
  `requirements.txt`, the frozen `features.vocab.json`, the six reports/scores,
  and `data/raw/*/manifest.json`.
- [ ] Record `sha256sum docs/analysis-code.sha256` in the tracker/CHANGELOG.
- [ ] Commit + push the freeze manifest and docs.
- [ ] **Hard stop:** no edits to `analysis/*.py`, the vocabulary, or the calib
  ids after this point. Any change is post-freeze → §10, exploratory if it
  touches the primary.

---

## 4. Boundary batch and test week

### 4.1 Boundary batch #14 (Wed 28 Oct 20:30 EAT)

- [ ] Option a: rows 31–32 start; option b: rows 30–31 start (row 30 training,
  row 31 test; freeze was through row 29).
- [ ] After completion: `state.json` advances by 2; `audit-guard.log status=0`;
  raw manifests pulled; W3 session notes present.
- [ ] Do not edit analysis code, ever, during the test week.

### 4.2 Daily B2 loop (each test batch)

- [ ] Batch log `rc=0`; guard `status=0`; `data/raw/<date>/manifest.json`.
- [ ] Clock alignment: win1 UTC within 60 s of host UTC (and Linux endpoints
  within 60 s). A larger skew invalidates the session window — repair before
  the next batch and append a CHANGELOG note.
- [ ] Session QC per stratum; executions `capture_verified`; technique markers;
  `verify-day.py` → `mark-verified.py` → `sync-labels.sh`.
- [ ] Test-week log row: batch EAT time, rows, session ids, QC eps, evidence,
  guard, manifest, verified-by.
- [ ] **W3 QC failure** is protocol-significant: do not silently alter the
  frozen test split. Run a documented replacement and obtain supervisor
  approval for the stand-in **before scoring**, or report the failed cell as
  missing. The test id list is fixed before any scores are computed.

---

## 5. Post-test scoring (after **Linux row 41**, Tue 3 Nov night or Wed 4 Nov
before the 20:30 batch)

Commands: `run-recipe.md` §4. Order and gates:

- [ ] Confirm all **9 Linux W3 rows** present (rows 31–33, 35–37, 39–41),
  QC-passed, evidence verified; `state.json next_index >= 42`.
- [ ] `$PY analysis/parser.py` → `$PY analysis/dataset.py` →
  `$PY analysis/features.py` (**no** `--build-vocab`).
- [ ] **Freeze check:** `~/.venvs/vsct-analysis/bin/python
  /tmp/opencode/verify-manifest.py` → all OK **before** any scoring.
  (The plain `sha256sum -c` will fail if the nightly pull rewrote a
  `data/raw/<day>/manifest.json` timestamp; the verifier checks raw archives
  by their recorded content hash, not the mutable manifest file hash.)
- [ ] `calib_check --linux-only --calib-rule ids:<9 frozen> --test-rule
  ids:<9 Linux test ids>`: calibration benign counts unchanged; test split
  exactly the 9 ids; nothing missing. (Never `last-per-cell` here.)
- [ ] C1 and C2 runs with the **pinned** `--calib-rule ids:…` and
  `--test-rule ids:…`, `--save-scores --tag linux-test`.
- [ ] Integrity spot-check: every weeks 1–2 day hash in the `linux-test`
  reports matches the `linux-w12` reports (feature files byte-identical);
  mismatches = stop and log §10 before scoring.
- [ ] Primary: `evaluate.py` C2 vs C1 on `--split test
  --primary-population rule-surfaced --budget aggregate
  --name C2-vs-C1-linux-test`.
- [ ] Mandatory secondary: same pair with `--budget matched`.
- [ ] Optional exploratory: C4 vs C1 (temporal/XGBoost), clearly labelled.
- [ ] Archive JSON/tables; no retuning; results are the single scored pass.

---

## 6. Do-not list

- Do not start a Windows session until **5 min after win1 boot** (post-boot
  SCA churn; row 14 on 21 Oct measured 1.76 when started ~1 min post-boot).
- Do not let any W3 session into calibration or training at A5/freeze.
- Do not re-apply `last-per-cell` at test time.
- Do not run test sessions manually (only cron/`run-day.sh`; documented,
  supervisor-approved replacements excepted).
- Do not edit analysis code, vocabulary, or calib ids after the freeze.
- Do not interpret A5 `calib`-split reports as results.
- **Do not score the test stream during the 20:30–21:30 EAT collection
  window**; wait until the batch finishes (or disable cron for the
  Windows-only rows) and run the scoring script in its own window.

## 7. Timing estimate (measure and correct at A5)

| Step | Estimate |
|---|---|
| A5 parser + dataset + features + calib | 30–45 min |
| Six `w12` runs + calib evaluation | 20–40 min |
| A6 manifest + verification | 5–10 min |
| Test-week daily checks (per batch) | 10–15 min |
| Post-test parser → features → verify-manifest → calib | 40–60 min |
| C1/C2 `linux-test` runs + primary/secondaries | 15–25 min |

The 23-hour A5/A6 window is ample; the critical path is row 30 + F1 sign-off.
