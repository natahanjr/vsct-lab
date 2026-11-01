# VSCT Thesis — Work Completed for Advisor Review
**Date:** 2026-11-01 | **Commit:** `8adc7f6` (+ collection updates) | **Proposal:** Final 26-Oct-2026 PDF
**Repo:** `natahanjr/vsct-lab` (private) | **Branch:** `main`

---

## One-Page Status for Advisor

| Proposal Requirement | Status | Evidence |
|---------------------|--------|----------|
| **General Objective** | **Design ✅  Implement ✅  Evaluate ⏳** | VSCT designed & implemented; test-week scoring pending |
| **SO1: Replicate & Characterize** | **Replicate ✅  Characterize 🟡** | C1 (RF static + global) frozen; dev calib-slice FNR known; test-week RQ1 pending |
| **SO2: Design & Implement VSCT** | **✅ COMPLETE** | Split conformal, Mondrian, τ_FP=5%, N_min=40, last-session-per-cell, 9 Linux IDs frozen |
| **SO3: Evaluate C2 vs C1** | **Machinery ✅  Execution ⏳** | All stats ready (McNemar, bootstrap, FPBC, execution-level); needs untouched test stream |
| **RQ1 / RQ2 / H1 / H2** | **⏳ Require test-week scoring** | — |

---

## What Is **Frozen & Cannot Change** (A6 Freeze, 2026-10-27 → 2026-10-30)

1. **Testbed**: 2 Ubuntu 22.04 VMs + attack-runner, Wazuh 4.14.9, isolated KVM, no production
2. **Collection design**: 27 Linux sessions, 9 cells (3 techniques × 3 regimes), 15 exec/cell
3. **Techniques**: T1548.003 (sudo), T1068 (SUID), T1078 (valid accounts) — Linux only
4. **Conditions**: C1 (RF static + global) vs **C2 (RF static + VSCT)** — **only these two**
5. **Primary endpoint**: Pooled low-volume **ML-layer FNR** (`rule_level > 0`) at **aggregate 5% FP**
6. **Mandatory secondary**: Per-stratum-matched reading (global baseline re-derived at single τ_FP-honouring threshold)
7. **Calibration slice**: 9 frozen Linux session IDs (3 low, 3 moderate, 3 high)
8. **Features**: Static only (189 keys, step3-v2, no daypart/hour), vocab frozen
9. **Code**: `analysis/baseline.py`, `calib_check.py`, `evaluate.py`, `features.py` — hashed
10. **Pre-registration**: v1.0 + §10 entries 1–9 (hash chain), delegated authority

---

## What Is **Done in Collection** (Weeks 1–2 + Test Week So Far)

| Phase | Sessions | Executions | Labelled Events | Verified |
|-------|----------|------------|-----------------|----------|
| Weeks 1–2 (train/calib) | 21 Linux / 30 total | 138 / 182 | 1,045,536 (228,282 mal + 817,254 ben) | 138 |
| Test week so far (rows 31–33, 35–37) | 6 Linux | 30 | 17,912 malicious (706/652/610; 5,340/5,419/5,185) | 30/30 |
| **Test week remaining** | **3 Linux (rows 39–41)** | **15 executions** | — | — |

**Linux test sessions collected**: **6/9** — rows 31–33 (low) and 35–37 (medium), all QC pass, 5 executions each.

---

## What Is **Aligned to Final Proposal** (Resolved Before Scoring)

| Mismatch (Pre-reg vs Final PDF) | Resolution (Pre-reg §10) |
|--------------------------------|--------------------------|
| Primary: C4 vs C1 → **C2 vs C1** | Entry 8 (2026-10-30) |
| Population: all-event → **rule-surfaced ML-layer** | Entry 8 |
| Corpus: Linux + Windows → **Linux only** | Entry 8 |
| C3–C5/IF: confirmatory → **exploratory/optional** | Entry 8 |
| Live integration / throughput → **out of scope** | Deviation rows 3, 4 closed |
| Execution-level secondary bug | Entry 9 (2026-10-30, fixed) |

---

## What **Remains** (Execution Only — No Design Decisions)

| Step | When | Command / Action |
|------|------|------------------|
| 1. Rebuild 1 Nov + confirm 6/9 | This morning | `parser.py` → `dataset.py` → `features.py`; `python3 collection/preflight-test.py` |
| 2. Collect rows 39–40 (high) | **Sun 1 Nov 20:30 EAT** | Cron runs row 39; guarded `run-extra-row.sh` runs row 40 after it (~20:50), with an AC-online guard |
| 3. Collect row 41 (high) + row 42 (Windows) | **Mon 2 Nov 20:30 EAT** | Cron → **Linux test complete after row 41** |
| 4. Verify 9/9 Linux test sessions | Tue 3 Nov | `python3 collection/preflight-test.py` |
| 5. One-shot scoring (guarded) | After preflight PASS | `bash collection/score-final.sh` |
| 6. F3: scoring/thresholding p50/p95 + CPU/mem | Post-freeze | Descriptive, no throughput |
| 7. Write Ch. 4–5 | After scoring | From `docs/results-chapter-outline.md` |
| 8. Supervisor countersignature | Nov 2026 | Pre-reg §10 entries |

---

## Key Numbers to Show Advisor

- **Labelled corpus (weeks 1–2):** 1,045,536 events (228,282 malicious + 817,254 benign)
- **Raw processed:** 1,467,615 events
- **Linux test sessions target:** 9 (45 executions) — **6/9 done (30 executions)**
- **Linux test malicious events so far:** 17,912 (706/652/610 low; 5,340/5,419/5,185 medium)
- **Calibration slice:** 9 frozen Linux IDs, `calib_check` PASS (low 2,664 / mod 74,999 / high 269,473 benign)
- **C1 dev calib-slice (rule-surfaced low):** FNR 0.514, n=74
- **C2 dev calib-slice (rule-surfaced low):** FNR 0.392, Δ=0.237, p=0.0020 (dev only)
- **A6 manifest:** 27 files hashed, `collection/verify-manifest.py` PASS (ignores mutable `pulled_at`)
- **Determinism check:** weeks 1–2 feature hashes **11/11 unchanged** after the full 1 Nov rebuild

---

## What to Say in the Meeting

> **"The design and implementation are complete and frozen per the 26-Oct proposal. The confirmatory scope is Linux-only, C1 vs C2, RF static, rule-surfaced ML-layer FNR at matched aggregate 5% FP budget. The test week is 6/9 Linux sessions collected (30 of 45 executions); 3 sessions (15 executions) remain over the next two nights. After the last Linux test row (row 41, Mon 2 Nov night), we run the one-shot scoring script which hard-guards on the A6 manifest and a 9/9 preflight — no test outcome can leak into the analysis. Then F3 latency measurement and thesis Chapters 4–5."**

---

## Files Advisor Can Review

| File | Purpose |
|------|---------|
| `docs/final-proposal-comparison-20261030.md` | Full proposal vs executed comparison |
| `docs/deviation-table.md` | Every deviation with impact/status (rows 3,4,6,9,19–22) |
| `docs/pre-registration.md` + `.sha256` | Frozen v1.0 + §10 entries 1–9 (hash chain) |
| `docs/analysis-code.sha256` | A6 manifest (27 files) |
| `docs/thesis-alignment.md` | Proposal-to-repo mapping |
| `docs/method-chapter-outline.md` | Chapter 3 write-up spec |
| `docs/results-chapter-outline.md` | Chapter 4–5 write-up spec (tables/figures pre-defined) |
| `docs/run-recipe.md` | Exact scoring commands (post-freeze) |
| `docs/a5-a6-runsheet.md` | Collection + scoring timeline |
| `docs/remaining-work.md` | Checklist with status |

---

## Integrity Guarantees (Show These to Prove No P-Hacking)

- **Pre-reg v1.0 hash:** `b4dae188...` (approved 2026-10-18, [name withheld] PhD)
- **§10 entries 8–9** recorded **before any test-week scoring** under delegated authority
- **A6 manifest** generated **before test-week scoring**; any post-freeze change → new §10 entry
- **Score-final.sh** refuses to run unless: (a) manifest verifies, (b) 9/9 Linux test sessions present
- **Test stream scored once**; no retuning, no post-hoc subgroup selection
- **C4 dev result** (adverse: all-event FNR 0.883→0.824, ML-layer 0.799→0.821, rule-stage miss 84.8%) **disclosed as exploratory**, not hidden

---

**Bottom line for advisor:** The method is implemented exactly as specified in the final 26-Oct proposal. The only thing between us and the confirmatory result is collecting the last 3 Linux test rows (two nights: rows 39–40, then row 41) and running the guarded one-shot scoring script.