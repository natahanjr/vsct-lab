# Remaining work tracker (VSCT thesis)

Status snapshot as of **2026-10-18** (analysis session). This file tracks
every leftover item to thesis completion; tick items off as they close.
Scope split reminder: `analysis/` + shared docs = analysis session;
`collection/` + `labels/` = collection session (official collection only via
`collection/` driver).

## A. Analysis pipeline (needs user approval to start)

- [ ] **A1 — Step 3 bookkeeping**: Step-3 section in `docs/analysis-schema.md`,
  PLAN.md entry, commit `analysis/features.py` + `features.vocab.json`.
  (Feature code itself is built & validated: Oct 17 252,695 + Oct 18 80,731
  events, 154-key feature space, 77 MB peak RSS, deterministic.)
- [ ] **A2 — pinned venv**: host python3 has no numpy/sklearn; create project
  venv with pinned `numpy`, `scikit-learn`, `xgboost` for Steps 4–5.
- [ ] **A3 — Step 4 (learners + calibration)**: RF / XGBoost / IsolationForest;
  calibration slice from weeks 1–2 (frozen rule: ≥40 low-stratum points);
  Mondrian VSCT thresholds; conditions C1–C5.
- [ ] **A4 — Step 5 (evaluation)**: FNR at fixed FPR, McNemar exact tests,
  bootstrap CIs, stratum-wise comparisons; validated on weeks 1–2 only.
- [ ] **A5 — regenerate at freeze**: vocab + features currently built from
  Oct 18 (only training-status day so far); rebuild from **all** weeks 1–2
  train days once week 2 collection completes.
- [ ] **A6 — code freeze before session #31 (~Oct 26)**: sha256 all analysis
  code + calibration rule into `docs/analysis-code.sha256`.

## B. Collection (clock-driven; verification only)

- [ ] **B1 — first unattended cron run** (tonight 20:30 EDT = 00:30 UTC,
  rows 8–10: win-low t1548_002 K=1, ep2-high t1548_003 K=5, ep2-high
  t1068 K=5): verify `collection/logs/cron.log` created, `state.json` →
  `runs_done:4 / next_index:11`, `data/raw/2026-10-19` manifests, QC pass.
  (Scheduler dry-run verified 2026-10-18T07:03Z — picks rows 8–10 correctly.)
- [ ] **B2 — daily cron verification** (~15 min/day until collection ends
  ~Oct 31): QC gates 1.1–1.6 (low) / 22–24 (moderate), single driver,
  hash-lock check (`plan.sha256`), `data/raw` manifests for expected dates,
  grep run log for pull errors (see E3).

## C. Confirmatory phase (gated on test week)

- [ ] **C1 — test-week run**: frozen pipeline on rows 31–45 (~Oct 31);
  C1–C5 comparison (VSCT vs global thresholds). No code changes after A6.
- [ ] **C2 — results**: tables/figures, significance tests, deviation audit
  vs pre-registration §10.

## D. Write-up

- [ ] **D1 — method chapter**: testbed, protocol, VSCT definition, feature
  pipeline (Steps 1–5).
- [ ] **D2 — results chapter + limitations**: stratum self-elevation ramp,
  dual-ingest document counting, instrumentation-key exclusion, Windows
  OpenSSH `sshd_<pid>` virtual users, uncapped exec-token family, etc.
  (all already documented in `analysis-schema.md` / this file).

## E. Loose ends — RESOLVED (dispositions documented)

- [x] **E1 — stray log** `collection/logs/run-2026-10-18T070307Z.log`:
  identified as a `--dry-run` scheduler verification (rows 8–10 selected,
  no sessions started, no state change, lab untouched); committed to git.
- [x] **E2 — week-plan "idx ≥ 100" replacement convention**: settled by
  documentation, no code change. Replacements are run manually via
  `collect.py run --note "official collection W<N> replacement for
  <session_id> …"` and recorded in `labels/exclusions.jsonl`
  (`docs/collection-plan.md` §QC). The 45-row `week-plan.tsv` stays fixed —
  it is covered by `collection/plan.sha256`, so adding rows would break the
  hash lock. `run-day.sh` lookup unchanged (never sees replacement rows).
- [x] **E3 — pull failures don't set FAIL**: documented limitation, no patch.
  `plan.sha256` covers `run-day.sh` + `week-plan.tsv`; patching the driver
  mid-experiment would break the frozen-collection-driver property.
  Mitigations: (i) pull output lands in the run log / `cron.log`; (ii) daily
  QC (B2) verifies `data/raw` manifests exist for the expected dates;
  (iii) missed pulls are repaired same-day idempotently with
  `./pull-archives.py --date YYYY-MM-DD` (no locked file touched).
  *If the project ever decides to patch: one-line rc check + documented
  `plan.sha256` bump + CHANGELOG entry — requires explicit user approval.*
- [x] **E4 — push decision**: user decided 2026-10-18 — **stay local only**
  ("forget about push"). No pushes to `origin`; the GitHub remote stays
  configured but unused. (Disk-redundancy risk accepted by the user.)

---
Last updated: 2026-10-18 (analysis session) — E1–E4 all closed; no push (local-only, user decision).
