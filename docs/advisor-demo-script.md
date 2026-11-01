# Advisor Demo Script — "Show, Don't Just Tell"
**Goal:** Walk the advisor through the frozen, proposal-aligned system in 10–15 minutes.

---

## Option A: Live Terminal Demo (Recommended — 10 min)

### 1. Open with the one-page status
```bash
cat ~/vsct-lab/docs/advisor-status-20261030.md | head -50
```

### 2. Show the proposal vs executed alignment
```bash
cat ~/vsct-lab/docs/final-proposal-comparison-20261030.md | head -80
```
> "This table maps every proposal requirement to what's implemented."

### 3. Prove the freeze integrity (most important for credibility)
```bash
# A6 manifest verification
grep -v '^#' ~/vsct-lab/docs/analysis-code.sha256 | sha256sum -c - | tail -3

# Content-hash-aware verifier (ignores mutable pulled_at)
python3 ~/vsct-lab/collection/verify-manifest.py
```
> "27 files hashed. Code, vocab, C1/C2 reports, raw archives — all match. The verifier checks raw archives by their *content hash*, not the mutable manifest timestamp, so nightly pulls don't break the freeze."

### 4. Show pre-registration hash chain (proves no post-hoc changes)
```bash
cat ~/vsct-lab/docs/pre-registration.sha256 | tail -20
```
> "v1.0 approved 2026-10-18. §10 entries 8–9 recorded 2026-10-30 *before any test scoring*. Hash chain is append-only."

### 5. Show the confirmatory conditions are exactly C1 vs C2 (not C4)
```bash
grep -A2 "confirmatory conditions" ~/vsct-lab/docs/thesis-alignment.md | head -10
```

### 6. Run the preflight (shows test-week readiness)
```bash
python3 ~/vsct-lab/collection/preflight-test.py
```
> "8/9 Linux test sessions so far; the last one runs tonight. Script refuses to score until 9/9 present."

### 7. Show the scoring script guards (proves no leakage)
```bash
head -50 ~/vsct-lab/collection/score-final.sh
```
> "Guards: (1) manifest verify, (2) 9/9 preflight, (3) calib_check with pinned IDs, (4) then score. No test outcome can leak."

### 8. Show the deviation table (transparency)
```bash
cat ~/vsct-lab/docs/deviation-table.md | grep -A1 "^| [0-9]" | head -40
```
> "Every divergence from pre-reg v1.0 documented with impact. Rows 19–22 = final-proposal alignments."

---

## Option B: Quick File Tour (If Advisor Prefers Reading — 5 min)

Send these 4 files before/during meeting:

| File | What It Shows |
|------|---------------|
| `advisor-status-20261030.md` | One-page executive summary |
| `final-proposal-comparison-20261030.md` | Full requirement→evidence mapping |
| `pre-registration.sha256` | Hash chain proving §10 entries pre-date scoring |
| `deviation-table.md` | All deviations with resolution |

---

## Option C: Visual Evidence (Screenshots to Prepare)

If meeting is remote or advisor wants slides, capture these:

| Screenshot | Command to Generate |
|------------|---------------------|
| **Manifest verify PASS** | `grep -v '^#' docs/analysis-code.sha256 \| sha256sum -c - \| tail -3` |
| **Preflight output** | `python3 ~/vsct-lab/collection/preflight-test.py` |
| **Calib_check PASS** | `python3 analysis/calib_check.py --linux-only --calib-rule ids:<9 IDs>` |
| **C1/C2 linux-w12 reports exist** | `ls -lh analysis/out/C*-linux-w12.report.json` |
| **Deviation table rows 19–22** | `grep -E "^\| 1[9-2][0-9] " docs/deviation-table.md` |
| **Pre-reg §10 entry 8–9** | `grep -A15 "entry 8\|entry 9" docs/pre-registration.md` |

---

## Talking Points Cheat Sheet

| If Advisor Asks... | You Say... |
|-------------------|------------|
| "How do I know you didn't change the code after seeing test data?" | "A6 manifest hashed 2026-10-30. `verify-manifest.py` checks 15 analysis files byte-for-byte. Any change → new §10 entry required. Test stream scored ONCE via `score-final.sh` which refuses without 9/9 preflight." |
| "Why C2 vs C1 not C4 vs C1?" | "Final 26-Oct proposal Table 3.1 makes C2 vs C1 the primary calibration effect. C4 vs C1 is optional temporal extension. Recorded in pre-reg §10 entry 8 before scoring." |
| "What about Windows data?" | "Final proposal §1.6/§3.2: Windows out of scope. 18 Windows sessions collected in weeks 1–2 but excluded from confirmatory train/calib/test. Deviation rows 6,9 closed." |
| "Is the live integration done?" | "Final proposal §1.6/§3.7: live integration explicitly out of scope. VSCT is an offline Python component. Deviation row 3 closed." |
| "What if the result is null/negative?" | "Thesis reports as measured. C4 dev result already adverse (ML-layer FNR 0.799→0.821) — disclosed as exploratory in deviation row 19 and results outline. No hiding." |
| "How many test sessions needed?" | "9 Linux test sessions (rows 31–33, 35–37, 39–41) = 45 executions, 5 per cell. 8/9 done; row 41 runs tonight. Scoring script enforces 9/9 before running." |

---

## Physical Artifacts to Bring

- **Printed**: `advisor-status-20261030.md` (1 page, double-sided)
- **Printed**: `deviation-table.md` rows 19–22 (the key alignments)
- **Laptop ready** with terminal at `~/vsct-lab` for live commands above
- **PDF proposal** open to Table 3.1, §3.8, Table 3.2 for cross-reference

---

## After the Meeting: Commit the Review

```bash
cd ~/vsct-lab
# Log the advisor review in remaining-work.md or a new brief
echo "$(date -u +%F) Advisor review: [outcome/notes]" >> docs/advisor-reviews.log
git add docs/advisor-reviews.log && git commit -m "advisor: review logged $(date -u +%F)"
```

---

## One-Sentence Close for Advisor

> **"The method is frozen per the 26-Oct proposal. The only thing between us and the confirmatory result is two more nights of collection (3 Linux sessions) and one guarded scoring run."**