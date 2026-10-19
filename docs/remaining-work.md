# Remaining work tracker (VSCT thesis)

Status snapshot as of **2026-10-18** (analysis session). This file tracks
every leftover item to thesis completion; tick items off as they close.
Scope split reminder: `analysis/` + shared docs = analysis session;
`collection/` + `labels/` = collection session (official collection only via
`collection/` driver).

## A. Analysis pipeline (needs user approval to start)

- [x] **A1 — Step 3 bookkeeping**: Step-3 section in `docs/analysis-schema.md`,
  PLAN.md entry, commit `analysis/features.py` + `features.vocab.json`.
  (Feature code itself is built & validated: Oct 17 252,695 + Oct 18 80,731
  events, 154-key feature space, 77 MB peak RSS, deterministic.)
  *2026-10-18: schema section + PLAN entry in place; code files on disk;
  commit parked under the local-only decision (E4). Note: the vocab lives in
  `analysis/out/` (gitignored) — regenerated + hashed at freeze (A5/A6).*
  *2026-10-18 (later): **committed** together with Steps 4–5 (see below).*
- [x] **A2 — pinned venv**: **done 2026-10-18** — `~/.venvs/vsct-analysis`
  (Python 3.12): scikit-learn 1.9.1, xgboost 3.4.1, numpy 2.5.4, scipy 1.18.1
  (+ joblib/narwhals/threadpoolctl/cloudpickle; `nvidia-nccl-cu13` is
  xgboost's declared dependency, unused on CPU); pinned in
  `analysis/requirements.txt`.
- [ ] **A3 — Step 4 (learners + calibration)**: RF / XGBoost / IsolationForest;
  calibration slice from weeks 1–2 (frozen rule: ≥40 low-stratum points);
  Mondrian VSCT thresholds; conditions C1–C5.
  *2026-10-18: `analysis/baseline.py` built + smoke-validated on the week-1
  corpus — all six runs (C1–C5 + IF); session-level splits, calibration
  reserved first; finite-sample split-conformal thresholds at τ = 5 %
  (strict `>`), N_min = 40 pooled shrink + flags; event-level FNR/FP per
  stratum + technique; dev reports in `analysis/out/`; contract documented
  in `docs/analysis-schema.md` §Step 4. Remaining: freeze the
  calibration-slice rule; full-corpus re-run after A5.*
  *2026-10-18 (later): **independently cross-verified** (analysis session) —
  all six conditions re-run from scratch: 6/6 identical metric snapshots,
  inputs/vocab/params hashes identical. Determinism audit found sklearn RF
  `n_jobs=-1` varies at machine epsilon (max 2.2e-16, zero decision diffs);
  RF/IF pinned to `n_jobs=1` for bitwise-reproducible exports (XGBoost
  `hist` already byte-identical), re-verified.*
- [ ] **A4 — Step 5 (evaluation)**: FNR at fixed FPR, McNemar exact tests,
  bootstrap CIs, stratum-wise comparisons; validated on weeks 1–2 only.
  *2026-10-18: built + dev-validated — `analysis/baseline.py --save-scores`
  exports per-event score/decision streams (`scores-<cond>-<tag>.ndjson.gz`);
  `analysis/evaluate.py` pairs two conditions on the identical stream
  (doc_id-verified positional alignment; doc_id-join fallback), computes
  Δ = 1 − FNR_treat(low)/FNR_base(low) with the one-sided exact McNemar test
  + 95 % bootstrap CIs, per-stratum/per-technique comparisons, achieved FP
  vs the 5 % ceiling, PR-AUC. Smoke: C4 vs C1 on the week-1 calibration
  slice (23,137 paired events; fallback path verified with a shuffled
  export). Remaining: full-corpus validation after A5 — nothing confirmatory
  until the freeze.*
  *2026-10-18 (later): **independently cross-verified** — reproduce from the
  fresh exports gave the identical primary line (low FNR 0.643 → 0.960,
  Δ = −0.494, CI [−0.644, −0.368], b=3 c=82, p=1.0, positional pairing).*
- [ ] **A5 — regenerate at freeze**: vocab + features currently built from
  Oct 18 (only training-status day so far); rebuild from **all** weeks 1–2
  train days once week 2 collection completes.
- [ ] **A6 — code freeze before session #31 (~Oct 26)**: sha256 all analysis
  code + calibration rule into `docs/analysis-code.sha256`.

### A6 freeze-review checklist (surface before hashing)

- [ ] **Calibration-slice rule**: confirm the harness default `last-per-cell`
  over (technique, regime, agent) on the full weeks 1–2 corpus — every
  stratum (incl. high) needs ≥ 40 benign calibration points, or an accepted
  shrinkage+flag rationale; freeze the exact `--calib-rule` string used.
- [x] **Idle-benign scope** — *decided 2026-10-18: keep excluded.* Faithful
  to §3 (corpus = attack windows + stratified benign samples) and §7 (test
  stream = sessions); primary endpoint unaffected by benign scope → no §10
  entry. Recorded in `docs/analysis-schema.md` §Step 4 ("Idle-benign
  scope"); FP-scope limitation noted for D2 (deployment-scope estimate =
  future work).
- [x] **Benign-only calibration note** — *settled 2026-10-18*: clarification
  appended to pre-registration §10 (first entry; hash chain updated in
  `docs/pre-registration.sha256` — v1.0 hash retained, append hash next to
  it). Rationale: the ≤ τ_FP ceiling is a benign-event claim; benign-only
  conformal quantiles enforce it directly; pooled calibration exceeds τ on
  benign events exactly when the malicious alert rate at the threshold < τ.
  No endpoint change (pre-test-week, no outcome data used).
- [ ] **Official run recipe**: fix the exact commands/tags for the A5
  full-corpus runs and the post-freeze test-week scoring (one tag; report +
  score exports + stats all hashed in the freeze record).
- [ ] **Freeze vs. pacing boundary (row 30/31)**: per current pacing the last
  week-2 session (row 30) and the first test session (row 31) fall in the
  *same* nightly batch (~Oct 28 if no night is missed — re-check after any
  missed night; pacing self-corrects and shifts batch boundaries). Decide at
  the A5 window, before that batch: **(a) preferred** — run row 30 as a
  documented early manual session (`collect.py`, `--note` official, state
  bumped, CHANGELOG entry) so A5 + freeze complete on the complete weeks 1–2
  corpus and the ≥ 40-calibration-points check is exact; **(b) fallback** —
  freeze with weeks 1–2 through row 29, log the difference (row 30 still
  joins training at run time; the calibration-rule confirmation is then
  approximate).
- [ ] **Hash set**: `analysis/*.py` + `requirements.txt` + `features.vocab.json`
  + calibration-rule string + learner params → `docs/analysis-code.sha256`.

## B. Collection (clock-driven; verification only)

- [x] **B1 — first unattended cron run** (2026-10-19 00:30Z, rows 8–10):
  **machinery verified end-to-end** — `cron.log` created by the scheduler,
  state → `runs_done:4 / next_index:11`, `data/raw/2026-10-19` pulled (132,290
  docs), hash-lock + pull clean, three sessions ran unattended. **Content
  incident found and repaired** (kernel auditing had been cleared on both
  Linux VMs by systemd-journald during an auto-upgrade + systemd re-exec on
  2026-10-18 ~06:36Z): sessions #9/#10 have zero archive evidence and #8
  failed on the Windows side → all three need replacement (B3). Repair +
  prevention done 03:11–03:15Z; full write-up in `collection/CHANGELOG.md`.
- [ ] **B2 — daily cron verification** (~15 min/day until collection ends
  ~Oct 31): QC gates 1.1–1.6 (low) / 22–24 (moderate) **+ expected-rate
  sanity** (high ≈136 eps, medium ≈23, low ≈1.3 — a "passing" stratum value
  at half the expected rate means a missing audit cascade: check
  `collection/logs/audit-guard.log`), single driver, hash-lock check
  (`plan.sha256`), `data/raw` manifests for expected dates, grep run log for
  pull errors (see E3); confirm the 20:15 audit guard ran with status=0.
- [ ] **B3 — remediate rows 8–10** (planned 2026-10-19, before the 20:30
  cron): (i) diagnose the Windows elevation failure on win-ep-1 (runbook
  checks + live UAC-play test; also check Windows Update churn); (ii) run
  three replacement sessions manually via `collect.py` (E2 convention) —
  win-low t1548_002 K=1, ep2-high t1548_003 K=5, ep2-high t1068 K=5;
  (iii) verify evidence → `mark-verified` → sync; (iv) exclusion entries +
  rep-counter voiding for the three failed cells.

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
Last updated: 2026-10-18 (analysis session) — A1 done; A2 done; Steps 4–5
built + dev-validated (parallel session) and independently cross-verified
(this session: 6/6 conditions + stats reproduced; RF/IF pinned
`n_jobs=1` for bitwise determinism); freeze-review checklist under A6:
2/5 settled (idle-benign scope documented; benign-only calibration
clarification in pre-registration §10) — calibration-slice rule, official
run recipe, hash set remain; **D1 method-chapter outline drafted**
(`docs/method-chapter-outline.md`); E1–E4 closed; no push (local-only, user
decision).
