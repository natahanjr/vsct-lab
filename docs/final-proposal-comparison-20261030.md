# Final Proposal vs Executed Work — 30 Oct 2026

**Documents compared**

- **Final proposal PDF:** `~/Desktop/Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`
  — 27 pages, created **2026-10-26 09:08 EAT**, PDF metadata subject **“MSc Thesis Proposal.”**
- **Earlier thesis DOCX:** `edf_thesis_proposal/Reducing False Negatives in Wazuh-Based Threat Detection.docx`
  (2026-10-18) — the document the repo's pre-registration and alignment docs were built against.
- **Executed work:** `vsct-lab` at commit `19f83b5`, state `{runs_done: 12, next_index: 35}`.

> **First finding: the PDF is a proposal, not a results thesis.** It ends at Chapter 4
> (Work and Budget Plan) plus References. There is no results, discussion, or conclusion
> chapter. The final thesis document with Chapters 4–5 still has to be written after the
> test week is scored. The comparison below is therefore against the **planned methods,
> scope, and metrics**, not against reported results.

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
| **General objective:** volume-adaptive threshold calibration for ML-enhanced Wazuh; reduce stealthy priv-esc FNs without degrading FP; FP budget matched within each stratum | VSCT implemented in `analysis/baseline.py`; C2 (RF static + stratum) frozen; per-stratum conformal calibration; `calib_check` PASS | ✅ method built; 🟡 primary mapping TBD |
| **SO1 Replicate/characterize:** RF static + global threshold; low (<2 eps) and high (50–150 eps); ≥12 execs per technique–regime cell; ≥60,000 labelled events | C1 frozen (`w12`); 15 Linux execs per cell after test week; 228,282 malicious + 817,254 benign = **1,045,536 labelled events** | ✅ |
| **SO2 Design/implement:** VSCT as an **offline Python component**; live integration out of scope | `analysis/baseline.py` + `analysis/evaluate.py`; C2 frozen | ✅ (live integration correctly out of scope) |
| **SO3 Evaluate:** C1 vs C2 on identical held-out stream; matched 5% FP; one-sided exact McNemar; 95% bootstrap CIs; execution-level secondaries; descriptive scoring latency | Evaluation code frozen; test week ongoing | 🟡 code ready; primary condition/population TBD |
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
| Windows endpoints out of scope | 18 Windows sessions exist; **out of confirmatory scope** | 🟡 exclude from analysis |

### 2.3 Features and models (§3.5–3.6)

| Requirement | Executed | Status |
|---|---|---|
| Static per-event feature set for C1–C2 | `features.py` static subset; C1/C2 use `--features static` | ✅ |
| Same Random Forest in every condition | C1/C2 RF (`n_estimators=300`, seed 42); C3–C5 use XGB | ✅ for C1/C2 |
| C1: global threshold at 5% FP ceiling | `scores-C1-w12`; global threshold 0.9949 | ✅ |
| C2: VSCT per-stratum conformal; N_min = 40; strict `>` | `scores-C2-w12`; `calib_check` PASS (low 3,572 / moderate 84,665 / high 269,473 benign) | ✅ |
| Temporal/behavioural features optional | Implemented as C3/C4; can be reported as optional extension | ✅ (extra) |
| XGBoost / Isolation Forest out of scope | C3/C4/C5/IF frozen; report as exploratory or omit | 🟡 scope decision |
| Session-grouped feature admission screen | `analysis/feature_admission.py`; `temp.daypart` removed | ✅ |

### 2.4 Evaluation (§3.8, Table 3.2)

| Requirement | Executed | Status |
|---|---|---|
| Temporal holdout: W1–W2 train + disjoint calibration; W3 untouched test; scored once | Pipeline enforces; test week not scored yet | ✅ |
| Primary: pooled low-volume **ML-layer FNR** at matched **aggregate 5%** FP budget | `evaluate.py --primary-stratum low --budget aggregate` | 🟡 code computes **all malicious events**, not rule-surfaced ML-layer (see §3.2) |
| Mandatory secondary: per-stratum-matched reading; global baseline re-derived at the single threshold honouring every stratum | `evaluate.py --budget matched`; `per_stratum_compliant_threshold` | ✅ |
| Per-technique and high-volume breakdowns (secondary/exploratory) | `by_technique`, `by_stratum` | ✅ |
| Precision, recall, F1, PR-AUC | `evaluate.py` emits per condition | ✅ |
| Alert-volume reduction vs rule-based Wazuh | `alert_volume` block | ✅ |
| Per-stratum FPR/coverage with binomial CIs; `a_s`, `C` | `fp` + `allocation` blocks | ✅ |
| One-sided exact McNemar (α = 0.05); 95% bootstrap CIs | `mcnemar`, `boot_delta_ci` | ✅ |
| Execution-level and clustered secondaries | `execution_level`, `cluster_robust_primary` | ✅ |
| Both aggregate and matched readings reported for every condition | `by_stratum`, `by_stratum_matched_budget`, `fp` | ✅ |
| Code/config hashed before scoring; scored once | **No `docs/analysis-code.sha256` manifest** | ❌ must generate before scoring |
| Python 3.12; pinned deps | Python **3.12.3**; `requirements.txt` present | ✅ |
| Conformal threshold = ⌈(n_s+1)(1−τ)⌉-th smallest benign score, strict `>` | Implemented in `baseline.py` | ✅ |
| Metrics, strata, unit, power, decision rules agreed with supervisor before scoring | Pre-reg v1.0 + §10 entries 1–7; delegated authority; countersignature pending | 🟡 |

### 2.5 Operational and governance

| Requirement | Executed | Status |
|---|---|---|
| Scoring/thresholding latency p50/p95, descriptive; CPU/memory | Not measured | ⏳ post-freeze (F3) |
| Throughput / live-pipeline overhead out of scope | Repo F3 plan still includes ≥500 eps and write-back | 🟡 narrow F3 |
| Pre-registration v1.0 frozen; §10 append-only | `docs/pre-registration.md` + hash chain | ✅ |
| A5/A6 freeze before test week | Commit `ee7b8b9` (2026-10-27); code hashes match | ✅ |
| Test week scored once | Not yet scored | ✅ (pending) |
| Supervisor countersignature | Delegated authority; “countersignature pending — no signature claimed” | 🟡 Nov 2026 |
| Public release / credential scrub | Repo private; publication now optional | 🟡 optional |

---

## 3. Critical mismatches that must be resolved before scoring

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

### 3.5 Stale alignment documents

- `docs/thesis-alignment.md` and `docs/method-chapter-outline.md` still describe the
  **18 Oct** scope: C4 vs C1 primary, live integration pending, SO4 throughput,
  Windows telemetry. They need to be re-based on the 26 Oct PDF.
- `docs/deviation-table.md` rows 3, 4, 6, 9 need updating:
  - **Row 3 (live integration):** closed — the final PDF explicitly descopes it.
  - **Row 4 (SO4):** narrow to descriptive scoring/thresholding latency + CPU/mem;
    throughput and write-back are out of scope.
  - **Rows 6/9 (Windows telemetry):** mark Windows as out of confirmatory scope.

### 3.6 Test week status and Windows rows

- **Done:** rows 31–34 (rows 33–34 ran at 20:30 EAT on 29 Oct; 6/6 verified just now).
  Current totals: **182 executions / 138 verified**; 49 collection records.
- **Remaining Linux:** rows 35–37 and 39–41 (6 rows, 30 executions).
- **Linux cell coverage after those rows:** **9 cells × 15 executions = 135**, exactly
  the final PDF's design; 27 Linux sessions.
- **Windows rows:** 38, 42–45 are out of scope. They will still run by cron unless
  skipped. Keeping them is harmless if excluded from analysis; skipping them would
  finish the Linux test week earlier but requires a deviation entry.
- **Schedule:** 35–36 tonight (Fri 30 Oct, 20:30 EAT); 37–38 Sat; 39–40 Sun; 41–42 Mon;
  43–45 Tue–Wed. Linux completes after row 41 (Mon night); scoring remains Wed 4 Nov
  ~21:15.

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

### 3.8 F3 operational measurements

- **Final PDF:** scoring/thresholding latency **p50/p95**, descriptive against the base
  study's sub-100 ms figure; CPU/memory use of the scoring component. **Throughput and
  live-pipeline overhead are out of scope.**
- **Repo F3 plan:** p95 < 100 ms, sustained ≥ 500 eps, write-back latency, deployment
  guide. Narrow this to the PDF: measure scoring/thresholding latency p50/p95 and
  CPU/memory on the reference host; report descriptively; state that throughput and
  write-back are out of scope. The pre-reg's operational acceptance target is partly
  out of scope; record a §10 entry if needed.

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
- Governance: pre-reg v1.0 + §10 entries 1–7; A6 freeze `ee7b8b9`.
- Test week: rows 31–34 done and verified.

**Remaining**

1. Decide the primary condition (C2 vs C1) and primary population (rule-surfaced vs
   all-event) — **before scoring**.
2. Decide strict Linux-only re-run vs pragmatic all-data models with disclosure.
3. Add the §10 entry(ies) and update the deviation table/alignment docs.
4. Generate and commit the A6 freeze manifest.
5. Collect Linux rows 35–37, 39–41 (6 rows, 30 executions).
6. Score the test week once (Wed 4 Nov ~21:15).
7. F3: scoring/thresholding latency p50/p95 + CPU/mem (no throughput).
8. Write thesis Chapters 4–5 in past tense, with the final PDF's scope.
9. Supervisor countersignature (Nov 2026); optional credential scrub/public release.

---

## 5. Bottom line

- **The collection design matches the final PDF exactly for the Linux core:** 27
  sessions, 9 technique–regime cells, 135 executions, 15 per cell, 5 test-week
  executions per cell, >1M raw events, >60k labelled events, Wazuh 4.14.9, Python
  3.12. This is a strong result.
- **The analysis plan does not yet match the final PDF:** the primary is C4 vs C1 in
  the pre-registration but C2 vs C1 in the final PDF; the current primary FNR uses all
  malicious events, while the final PDF defines the ML-layer rate over rule-surfaced
  events; the `w12` models were trained/calibrated on Windows as well as Linux; and the
  A6 freeze manifest is missing.
- **These are fixable before scoring, but they are decisions, not housekeeping.** They
  require a §10 entry, a re-freeze manifest, and supervisor countersignature. Do not
  score the test week until they are resolved.
