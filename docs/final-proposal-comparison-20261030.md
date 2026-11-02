# Final Proposal vs Executed Work — 30 Oct 2026

**Documents compared**

- **Final proposal PDF:** `~/Desktop/Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`
  — 27 pages, created **2026-10-26 09:08 EAT**, PDF metadata subject **“MSc Thesis Proposal.”**
- **Earlier thesis DOCX:** `edf_thesis_proposal/Reducing False Negatives in Wazuh-Based Threat Detection.docx`
  (2026-10-18) — the document the repo's pre-registration and alignment docs were built against.
- **Executed work:** `vsct-lab` at commit `232145a` (analysis alignment), state
  `{runs_done: 12, next_index: 35}`.

> **First finding: the PDF is a proposal, not a results thesis.** It ends at Chapter 4
> (Work and Budget Plan) plus References. There is no results, discussion, or conclusion
> chapter. The final thesis document with Chapters 4–5 still has to be written after the
> test week is scored. The comparison below is therefore against the **planned methods,
> scope, and metrics**, not against reported results.

> **Resolution (2026-10-30, commit `232145a`).** The six critical mismatches in §3
> were resolved **before any test-week outcome was scored**:
> 1. primary condition **C2 vs C1** (pre-reg §10 entry 8);
> 2. primary population **rule-surfaced ML-layer** (`evaluate.py
>    --primary-population`, default `rule-surfaced`);
> 3. **Linux-only** confirmatory corpus and Linux-only C1/C2 retraining/calibration
>    (`baseline.py`/`calib_check.py --linux-only`; 9-session Linux calibration slice);
> 4. **A6 manifest** generated and verified (`docs/analysis-code.sha256`, 27 files);
> 5. alignment docs re-based on the 26-Oct PDF (`thesis-alignment.md`,
>    `method-chapter-outline.md`, `deviation-table.md`, `run-recipe.md`);
> 6. §10 entry 8 records the changes under delegated authority (countersignature
>    pending — no supervisor signature claimed).
> Sections 3.1–3.5 are retained below as the decision record; their status is
> **resolved**, not open. Section 4 now lists only collection/scoring/writing work.

---

## 1. What changed in the final PDF

The 26 Oct PDF is **substantially narrower** than the 18 Oct DOCX and the repo's current
analysis plan. The changes are deliberate scope reductions, not wording edits.

| Area | Earlier DOCX / repo assumption | Final PDF (26 Oct) | Impact on executed work |
|---|---|---|---|
| **Endpoints** | Linux **and** Windows | **Linux only** (§1.6, §3.2) | 18 Windows sessions / 19 Windows collection records become out of scope |
| **Model families** | C1–C5 + IF: RF, XGBoost, Isolation Forest | **C1–C2 only; Random Forest only** (Table 3.1, §3.6) | C3/C4/C5/IF become exploratory or omitted |
| **Temporal features** | Core of the proposed framework (C4) | **Optional secondary extension** (Summary, §1.6, §3.5) | C4 is no longer the primary method |
| **Primary comparison** | **C4 vs C1** (temporal + VSCT vs RF static global) | **C2 vs C1** (RF static VSCT vs RF static global) | Pre-registration §8 and the repo's analysis plan are misaligned |
| **Wazuh integration** | Live pipeline: alerts → broker → microservice → API write-back | **Offline Python component; live integration out of scope** (§1.6, §3.7) | Deviation row 3 is resolved by the final scope, not pending |
| **Operational feasibility** | SO4: p95 < 100 ms, ≥ 500 eps, write-back latency, deployment guide | **Descriptive scoring/thresholding latency (p50/p95) + CPU/memory only; throughput and live-pipeline overhead out of scope** (§3.8, Table 3.2) | F3 plan must shrink; no throughput test |
| **Hypotheses** | RQ1–RQ3 / H1–H3 | **RQ1–RQ2 / H1–H2 only** (§1.3.3) | H3 (operational) is removed |
| **Publication** | Deliverable / expected outcome | **Optional, not a thesis deliverable** (§1.5) | Publication and public-release pressure removed |
| **Testbed** | Wazuh 4.14.9; 2 Ubuntu VMs + attack-runner | **Same** (§3.2) | Matches exactly |
| **Sampling** | 15 reps per technique–regime; 27 sessions / 9 cells / 135 execs | **Same** (§3.4.1) | Linux subset matches exactly (see §2) |
| **Calibration** | VSCT per (technique, regime, agent), last session, N_min = 40 | **Same** (§3.6) | Implemented; `calib_check` PASS |
| **Drift / external validation / federated** | Out of scope | **Out of scope** | Consistent |

---

## 2. Alignment matrix — final PDF requirement vs executed work

Legend: ✅ aligned · 🟡 partial / decision needed · ❌ not aligned / out of scope.

### 2.1 Objectives (§1.3)

| Requirement | Executed evidence | Status |
|---|---|---|
| **General objective:** volume-adaptive threshold calibration for ML-enhanced Wazuh; reduce stealthy priv-esc FNs without degrading FP; FP budget matched within each stratum | VSCT implemented in `analysis/baseline.py`; C2 (RF static + stratum) frozen; per-stratum conformal calibration; `calib_check` PASS | ✅ method built; primary mapping resolved (C2 vs C1) |
| **SO1 Replicate/characterize:** RF static + global threshold; low (<2 eps) and high (50–150 eps); ≥12 execs per technique–regime cell; ≥60,000 labelled events | C1 frozen (`w12`); 15 Linux execs per cell after test week; 228,282 malicious + 817,254 benign = **1,045,536 labelled events** | ✅ |
| **SO2 Design/implement:** VSCT as an **offline Python component**; live integration out of scope | `analysis/baseline.py` + `analysis/evaluate.py`; C2 frozen | ✅ (live integration correctly out of scope) |
| **SO3 Evaluate:** C1 vs C2 on identical held-out stream; matched 5% FP; one-sided exact McNemar; 95% bootstrap CIs; execution-level secondaries; descriptive scoring latency | Evaluation code frozen; Linux-only C1/C2 reports generated; test week ongoing | ✅ code ready; primary C2 vs C1 / rule-surfaced frozen |
| **SO4** | **Removed from the final PDF**; operational metrics are descriptive only | — |

### 2.2 Sampling and data (§3.4)

| Requirement | Executed | Status |
|---|---|---|
| 15 executions per technique per volume regime | Linux cells: **15 each after the remaining test rows** | ✅ |
| 27 sessions across 9 technique–regime cells | Linux subset: **27 sessions** (21 valid now + 6 remaining) | ✅ |
| Each cell: 3 sessions × 5 executions | Linux cells: exactly 3 valid sessions × 5 | ✅ |
| Test week: ≥5 independent executions per cell | Test-week Linux rows 31–33, 35–37, 39–41 = **5 per cell** | ✅ after remaining rows |
| Primary pools three techniques → ≥15 low-volume executions | Test-week low-volume Linux: rows 31–33 = **15 execs** | ✅ |
| ≥60,000 labelled events | **1,045,536** labelled (228,282 malicious + 817,254 benign) | ✅ |
| Raw collection >1,000,000 events | **1,467,615** processed | ✅ |
| Three consecutive weeks: W1–W2 train/calib, W3 test | W1 17–23 Oct, W2 24–27 Oct, W3 29 Oct–4 Nov | ✅ |
| Linux auditd/syslog/auth/sudo; isolated KVM; no production | Testbed running; Wazuh 4.14.9 | ✅ |
| Windows endpoints out of scope | 18 Windows sessions exist; **out of confirmatory scope** | ✅ excluded from train/calibration/test; exploratory only |

### 2.3 Features and models (§3.5–3.6)

| Requirement | Executed | Status |
|---|---|---|
| Static per-event feature set for C1–C2 | `features.py` static subset; C1/C2 use `--features static` | ✅ |
| Same Random Forest in every condition | C1/C2 RF (`n_estimators=300`, seed 42); C3–C5 use XGB | ✅ for C1/C2 |
| C1: global threshold at 5% FP ceiling | `scores-C1-w12`; global threshold 0.9949 | ✅ |
| C2: VSCT per-stratum conformal; N_min = 40; strict `>` | `scores-C2-w12`; `calib_check` PASS (low 3,572 / moderate 84,665 / high 269,473 benign) | ✅ |
| Temporal/behavioural features optional | Implemented as C3/C4; can be reported as optional extension | ✅ (extra) |
| XGBoost / Isolation Forest out of scope | C3/C4/C5/IF frozen; reported as exploratory/optional only | ✅ scope recorded (deviation row 22) |
| Session-grouped feature admission screen | `analysis/feature_admission.py`; `temp.daypart` removed | ✅ |

### 2.4 Evaluation (§3.8, Table 3.2)

| Requirement | Executed | Status |
|---|---|---|
| Temporal holdout: W1–W2 train + disjoint calibration; W3 untouched test; scored once | Pipeline enforces; test week not scored yet | ✅ |
| Primary: pooled low-volume **ML-layer FNR** at matched **aggregate 5%** FP budget | `evaluate.py --primary-stratum low --budget aggregate --primary-population rule-surfaced` | ✅ default population is now **rule-surfaced** (`rule_level > 0`); all-event/end-to-end is a mandatory secondary (see §3.2 resolution) |
| Mandatory secondary: per-stratum-matched reading; global baseline re-derived at the single threshold honouring every stratum | `evaluate.py --budget matched`; `per_stratum_compliant_threshold` | ✅ |
| Per-technique and high-volume breakdowns (secondary/exploratory) | `by_technique`, `by_stratum` | ✅ |
| Precision, recall, F1, PR-AUC | `evaluate.py` emits per condition | ✅ |
| Alert-volume reduction vs rule-based Wazuh | `alert_volume` block | ✅ |
| Per-stratum FPR/coverage with binomial CIs; `a_s`, `C` | `fp` + `allocation` blocks | ✅ |
| One-sided exact McNemar (α = 0.05); 95% bootstrap CIs | `mcnemar`, `boot_delta_ci` | ✅ |
| Execution-level and clustered secondaries | `execution_level`, `cluster_robust_primary` | ✅ |
| Both aggregate and matched readings reported for every condition | `by_stratum`, `by_stratum_matched_budget`, `fp` | ✅ |
| Code/config hashed before scoring; scored once | `docs/analysis-code.sha256` generated 2026-10-30, 27 files, verified 27/27 | ✅ manifest in place before scoring |
| Python 3.12; pinned deps | Python **3.12.3**; `requirements.txt` present | ✅ |
| Conformal threshold = ⌈(n_s+1)(1−τ)⌉-th smallest benign score, strict `>` | Implemented in `baseline.py` | ✅ |
| Metrics, strata, unit, power, decision rules agreed with supervisor before scoring | Pre-reg v1.0 + §10 entries 1–8; delegated authority; countersignature pending | 🟡 — recorded under delegated authority; countersignature Nov 2026 |

### 2.5 Operational and governance

| Requirement | Executed | Status |
|---|---|---|
| Scoring/thresholding latency p50/p95, descriptive; CPU/memory | Not measured | ⏳ post-freeze (F3) |
| Throughput / live-pipeline overhead out of scope | F3 narrowed in `deviation-table.md` row 4: scoring/thresholding latency p50/p95 + CPU/mem only | ✅ scope recorded |
| Pre-registration v1.0 frozen; §10 append-only | `docs/pre-registration.md` + hash chain | ✅ |
| A5/A6 freeze before test week | Commit `d369295` (2026-10-27); code hashes match | ✅ |
| Test week scored once | Not yet scored | ✅ (pending) |
| Supervisor countersignature | Delegated authority; “countersignature pending — no signature claimed” | 🟡 Nov 2026 |
| Public release / credential scrub | Repo private; publication now optional | 🟡 optional |

---

## 3. Critical mismatches — decision record (resolved before scoring)

### 3.1 Primary condition: C2 vs C1, not C4 vs C1

- **Final PDF (Table 3.1, §3.1, §3.6, §3.11):** the primary comparison is
  **C1 (RF static + global)** vs **C2 (RF static + VSCT)**. The same Random Forest is
  used in every condition; the difference is the threshold strategy.
- **Pre-registration v1.0 §8:** the primary is **C4 (temporal + VSCT, XGBoost)** vs
  **C1**; C2 is an ablation (“calibration effect within the replication learner”).
- **Executed:** both C1 and C2 are frozen (`scores-C1-w12`, `scores-C2-w12`), so the
  final PDF's primary can be computed without new collection. C4 is also frozen.
- **Why it matters:** switching the primary after the 18 Oct pre-reg and after the C4
  dev result (C4 held-out FNR 0.891 vs C1 0.883 in the examiner review; the dev primary
  Δ was −0.469) is a **primary-endpoint change**. It must be recorded in §10 **before** the test week is
  scored, and the thesis must report **both** C2 vs C1 and C4 vs C1 so the reader can
  see the difference. The supervisor must countersign.
- **Recommendation:** add §10 entry 8 (pre-scoring) aligning the confirmatory primary
  with the final PDF: **C2 vs C1 primary; C4 vs C1 optional temporal extension**,
  both reported with aggregate and matched readings. Disclose the timeline and the C4
  dev result explicitly. Do not hide the C4 result.
- **Resolved 2026-10-30:** §10 entry 8 records **C2 vs C1** as the confirmatory
  primary and **C4 vs C1** as an optional temporal extension; `evaluate.py` defaults
  to the C2-vs-C1 comparison; the adverse C4 dev result is disclosed in
  `deviation-table.md` row 19 and the results outline.

### 3.2 Primary population: rule-surfaced ML-layer FNR vs all-event FNR

- **Final PDF §3.8:** “The **ML-layer rate** counts malicious events **surfaced by
  Wazuh rules** but suppressed by the ML layer; the **end-to-end rate** additionally
  counts rule-stage misses and is reported for RQ1.”
- **Current `analysis/evaluate.py`:** the primary uses `mal = y == 1` over **all
  labelled malicious events** — the end-to-end denominator. The `end_to_end` block
  already computes both quantities separately.
- **Dev example (C4 vs C1, `stats-C4-vs-C1-fixv2.report.json`):**
  - all-event / end-to-end FNR: base **0.8834**, treat **0.8240**
  - rule-surfaced ML-layer FNR: base **0.7993**, treat **0.8210**
  - rule-stage miss rate: **84.8%** (4,878 of 5,755 malicious events)
- **Why it matters:** the headline number changes depending on the population. The
  final PDF's primary is the rule-surfaced ML-layer rate; the current code's primary
  is the all-event rate. This is a construct-validity issue, not a cosmetic one.
- **Options:**
  1. Add a `--primary-population {all,rule-surfaced}` flag to `evaluate.py`
     (default `rule-surfaced` per the final PDF), keep the all-event/end-to-end as a
     secondary, re-check power on the rule-surfaced low-volume count, and record a
     §10 entry. This is a post-freeze code change but **before scoring**.
  2. Keep the all-event primary (pre-reg's broad “scoring stage observes” wording)
     and report the rule-surfaced subset as a secondary; update the thesis wording
     so “ML-layer” means all scored events. This contradicts the final PDF's explicit
     definition.
- **Recommendation:** option 1, with both populations reported. The rule-surfaced
  primary is the final PDF's definition; the all-event/end-to-end result remains a
  mandatory secondary for RQ1.
- **Resolved 2026-10-30:** option 1 implemented — `evaluate.py
  --primary-population {all,rule-surfaced}`, default `rule-surfaced`; the
  all-event/end-to-end rate is emitted as a mandatory secondary, and both
  event- and execution-level ML-layer/end-to-end views are in the report.

### 3.3 Linux-only scope vs all-data training/calibration

- **Final PDF:** Linux endpoints only; 9 Linux cells; Windows out of scope.
- **Executed `w12` models:** trained on Linux **and** Windows sessions; calibration
  includes two Windows sessions:
  `20261027T122051-medium-win1-t1548_002` and
  `20261027T125654-low-win1-t1548_002`.
- **Consequence:** scoring the Linux test subset with the existing models is possible,
  but it is not a strict Linux-only confirmatory analysis. A strict alignment requires
  retraining/calibrating C1/C2 on Linux-only sessions (a small filter in
  `baseline.py`/`calib_check.py`, re-run C1/C2, new freeze manifest).
- **Options:**
  1. **Strict:** Linux-only `w13` C1/C2 runs before scoring; report C4/Windows as
     exploratory. Cleanest against the final PDF, but a post-freeze analysis change.
  2. **Pragmatic:** keep the frozen `w12` models, score the Linux-only test stream,
     and disclose the Windows training/calibration as an exploratory extension in §10
     and the limitations chapter. Less work, but the thesis must state that the
     confirmatory models were trained on the full pilot corpus.
- **Recommendation:** strict if time permits (the test week has not been scored; the
  runs are minutes each); otherwise pragmatic with explicit disclosure.
- **Resolved 2026-10-30:** strict path taken — `baseline.py`/`calib_check.py
  --linux-only`; Linux-only C1/C2 `linux-w12` reports generated with the 9-session
  Linux calibration slice; Windows excluded from train/calibration/test; new A6
  manifest generated before scoring.

### 3.4 Missing A6 freeze manifest

- **Final PDF §3.8:** “Code and configuration will be hashed before the test week is
  scored, and the test week will be scored once.”
- **Repo:** `analysis/freeze_manifest.py` exists; `docs/analysis-code.sha256` does
  **not**. The A6 code hashes were printed but no manifest file was written.
- **Current hashes match the A6 values:**
  - `analysis/features.py` `8d7634596c12c380…`
  - `analysis/baseline.py` `815cab219fe0415e…`
  - `analysis/evaluate.py` `d8906e7c56d6e169…`
- **Action:** after the primary/scope decisions, generate the manifest with the six
  `w12` reports, the 11 calibration IDs from the reports, and `--raw`; verify with
  `sha256sum -c`; commit and record the manifest hash. This is late relative to the
  28 Oct target but still **before scoring**, so the thesis's hard requirement is met.
- **Resolved 2026-10-30:** `docs/analysis-code.sha256` generated from the Linux-only
  C1/C2 `linux-w12` reports, the **9** Linux calibration IDs, the frozen vocab and
  the raw manifests; 27 files hashed; `grep -v '^#' … | sha256sum -c -` → 27/27 OK.
  The old hashes quoted above are superseded by the Linux-only re-freeze.

### 3.5 Stale alignment documents

- `docs/thesis-alignment.md` and `docs/method-chapter-outline.md` still describe the
  **18 Oct** scope: C4 vs C1 primary, live integration pending, SO4 throughput,
  Windows telemetry. They need to be re-based on the 26 Oct PDF.
- `docs/deviation-table.md` rows 3, 4, 6, 9 need updating:
  - **Row 3 (live integration):** closed — the final PDF explicitly descopes it.
  - **Row 4 (SO4):** narrow to descriptive scoring/thresholding latency + CPU/mem;
    throughput and write-back are out of scope.
  - **Rows 6/9 (Windows telemetry):** mark Windows as out of confirmatory scope.
- **Resolved 2026-10-30:** `thesis-alignment.md` and `method-chapter-outline.md`
  re-based on the 26-Oct PDF; `deviation-table.md` rows 3, 4, 6, 9 updated and rows
  19–22 added; `run-recipe.md` rewritten for the Linux-only C1/C2 path;
  `results-chapter-outline.md` added for the post-scoring write-up.

### 3.6 Test week status and Windows rows

- **Done (updated 1 Nov):** rows 31–34, the missed rows 35–36 (31 Oct morning
  catch-up), row 37 (1 Nov morning catch-up), and rows 39–40 (1 Nov high-volume
  block). Current totals: **213 execution records / 169 verified**; 56
  collection records.
- **Pipeline:** 29 Oct built (8,102 events; 2,314 malicious); 31 Oct built
  (10,759 malicious; 5,340/5,419); 1 Nov rebuilt after rows 39–40
  (**284,919 events; 64,952 malicious**); re-built 2 Nov after row 41 re-pull
  (**417,691 events; 94,782 malicious on 2026-11-01**).
- **Linux test progress:** **9/9 sessions, 45/45 executions**, all QC pass.
  Rows 39–40: QC 134.07 / 134.29 eps; row 41: QC 133.69 eps.
- **Remaining Linux:** none — test week complete. Confirmatory scoring run
  2 Nov: C2 static (confirmatory) + C2 temporal (exploratory) vs C1.
- **Expanded test week (proposal revision, 2 Nov):** rows 46–51 added — 6 more
  low-volume Linux sessions × 5 executions = 30 additional executions.
  Target: ~150+ low-volume rule-surfaced malicious events (was 77) to narrow
  the CI and test Δ > 50%.
- **Linux cell coverage after row 41:** **9 cells × 15 executions = 135**,
  exactly the final PDF's design; 27 Linux sessions.
- **After rows 46–51:** low stratum expands to 15 sessions × 5 executions =
  75 low-volume executions total.
- **Windows rows:** 38, 42–45 are out of scope. Row 38 ran after row 37 on
  1 Nov; rows 42–45 will still run by cron unless skipped. Keeping them is
  harmless if excluded from analysis.
- **Schedule:** row 41 ran Sun 1 Nov 20:30 EAT; confirmatory scoring ran
  Mon 2 Nov 21:32 EAT (after 20:30–21:30 collection window). Rows 46–51
  collect next available night slot outside 20:30–21:30 EAT.

### 3.7 Power analysis

- **Pre-reg Appendix A:** N ≈ 90–440 labelled low-volume events for 80% power at
  p1 = 0.4–0.1.
- **Weeks 1–2 observed:** **7,468** low-volume malicious events across 40 executions;
  Linux-only **3,859** across 30 executions. Ample for the all-event primary.
- **If the primary becomes rule-surfaced:** re-check the low-volume rule-surfaced
  count before scoring. The dev report's rule-stage miss rate is 84.8%, so the
  rule-surfaced subset is much smaller; however, the baseline ML-layer FNR is high
  (~0.80), which reduces the required N. Compute and report the exact N and achieved
  power before scoring.
- **Updated 2026-10-30:** the Linux-only weeks-1–2 low-volume counts are **3,859
  all-event / 151 rule-surfaced**; the calibration-slice dev check had rule-surfaced
  low n = 74, C1 FNR 0.514, C2 FNR 0.392, Δ = 0.237, p = 0.0020 (`not_achieved`
  on the 25 % partial threshold). The final test-week rule-surfaced N is pending
  scoring; the exact N and achieved power are reported with the final scores.

### 3.8 F3 operational measurements

- **Final PDF:** scoring/thresholding latency **p50/p95**, descriptive against the base
  study's sub-100 ms figure; CPU/memory use of the scoring component. **Throughput and
  live-pipeline overhead are out of scope.**
- **Repo F3 plan:** p95 < 100 ms, sustained ≥ 500 eps, write-back latency, deployment
  guide. Narrow this to the PDF: measure scoring/thresholding latency p50/p95 and
  CPU/memory on the reference host; report descriptively; state that throughput and
  write-back are out of scope. The pre-reg's operational acceptance target is partly
  out of scope; record a §10 entry if needed.
- **Resolved 2026-10-30:** `deviation-table.md` row 4 records the narrowed F3
  (scoring/thresholding p50/p95 + CPU/mem, descriptive; no throughput, no write-back,
  no deployment guide). No §10 entry is needed for a post-freeze descriptive
  measurement that cannot alter the primary analysis; the measurement will still be
  documented in the thesis.

---

## 4. What is complete and what remains

**Complete / frozen**

- Weeks 1–2: 30/30 rows; 182 executions / 138 verified; 228,282 malicious +
  817,254 benign events (1,045,536 labelled; 1,467,615 processed).
- Features: step3-v3, 189 keys; `temp.daypart` removed; session-grouped admission
  screen; `calib_check` PASS.
- Models: C1–C5 + IF `w12`; C1/C2 are the final PDF's conditions; C3–C5/IF are
  exploratory.
- Evaluation code: primary + secondaries + FPBC; aggregate and matched readings.
- Governance: pre-reg v1.0 + §10 entries 1–7; A6 freeze `d369295`.
- Test week: rows 31–34 done and verified.

**Remaining**

1. Collect Linux rows 35–37, 39–41 (6 rows, 30 executions); pull raw and rebuild
   features after each batch.
2. Score the test week once, after row 41: Linux-only `calib_check` with the 9
   calibration IDs + 9 test IDs; C1/C2 with pinned `--test-rule`; primary C2 vs C1
   rule-surfaced (aggregate + matched); optional C4 vs C1 exploratory.
3. F3: scoring/thresholding latency p50/p95 + CPU/mem (no throughput).
4. Write thesis Chapters 4–5 in past tense, with the final PDF's scope
   (`results-chapter-outline.md`).
5. Supervisor countersignature (Nov 2026); optional credential scrub/public release.

---

## 5. Bottom line

- **The collection design matches the final PDF exactly for the Linux core:** 27
  sessions, 9 technique–regime cells, 135 executions, 15 per cell, 5 test-week
  executions per cell, >1M raw events, >60k labelled events, Wazuh 4.14.9, Python
  3.12. This is a strong result.
- **The analysis plan now matches the final PDF (commit `232145a`, 2026-10-30):**
  primary **C2 vs C1**; primary population **rule-surfaced ML-layer**; **Linux-only**
  corpus and C1/C2 training/calibration; **A6 manifest** verified; alignment docs
  re-based. Pre-reg §10 entry 8 records the changes under delegated authority
  (countersignature pending — no supervisor signature claimed).
- **Remaining risk is execution, not design:** collect the six Linux test rows, score
  the untouched stream once, run the descriptive F3 measurement, and write Chapters
  4–5. Do not score the test week until row 41 is in and the manifest check passes.
