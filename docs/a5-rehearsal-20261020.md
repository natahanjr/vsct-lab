# A5 rehearsal — 2026-10-20 (daytime dry run of the Oct 28 freeze chain)

**Status:** rehearsal complete (partial weeks 1–2 corpus, rows 1–13). Nothing
here is confirmatory; no test-week data exists. Purpose: find breakage in the
A5/A6 chain *before* the 23-hour window on 28 Oct, and re-verify the gates.

**Run:** `analysis/parser.py` → `dataset.py` → `features.py --build-vocab` →
`calib_check.py --calib-rule last-per-cell` (recipe §1a–§1c), venv
`~/.venvs/vsct-analysis`. Artifacts: `analysis/out/` (gitignored, local).

> **Artifact location (final):** the rehearsal artifacts were parked **out of**
> `analysis/out/` afterwards to leave the shared analysis workspace exactly as
> the parallel analysis session left it (its dev reports are built against the
> Oct-18 vocabulary; the rehearsal rebuilt the vocabulary over 4 days, so mixing
> the two in one directory would have been inconsistent). Parked copies:
> `/tmp/opencode/vsct-rehearsal-out/` (Oct 19/20 event + dataset + feature
> outputs) and `/tmp/opencode/vsct-out-bak-20261020/` (pre-rehearsal `out/`
> snapshot). Both are **outside the repo and regenerable** — the authoritative
> record of this rehearsal is this document, and the A5 build on 28 Oct
> reproduces everything from the immutable raw pulls.

**Corpus:** 4 raw days (17–20 Oct), 915,003 events → 503,482 kept,
13 included sessions, 53 included execs.

---

## 1. Gates — results

| Gate (runsheet §2.1) | Result | Verdict |
|---|---|---|
| Parser: identity check green | 0 malformed / 0 dup ids / 0 missing-timestamp on all 4 days | ✅ |
| Parser: every raw day present | 4/4 days parsed | ✅ |
| `exclusions_file_only == []` | `[]` | ✅ |
| `exclusions_file_no_record == ["20261020T003002-high-ep1-t1078"]` | exactly that one (the aborted row-11 attempt) | ✅ as predicted |
| `zero_event_execs == []` | `[]` | ✅ |
| `unverified_included_execs == []` | `[]` | ✅ |
| per-day `audit_malicious_in_excluded_window == 0` | 0 on all 4 days | ✅ |
| QC strata sanity | low 1.16–1.61, medium 22.83–23.00 (Windows medium 16.77), high 134.04–134.16; **no half-rate values** in the included set | ✅ |
| Features: vocabulary rebuilt from full corpus | 502,862 events over 4 days; `caps` **identical** to the Oct-18 dev vocab, `categories` differ (expected — larger corpus) | ✅ |
| `calib_check`: ≥ 40 benign calibration points per stratum | **FAIL — `high` = 0** | ⚠️ see §3 |

## 2. New finding — the Oct 18 raw archive was superseded (benign)

The Oct 18 parser output changed between the Oct-18 dev run and this
rehearsal. Cause: the **raw archive**, not the parser.

- old input sha `95abfe66…` (81,856 raw lines) → new `5502db71…` (99,610 lines)
- manifest `data/raw/2026-10-18/manifest.json` records `pulled_at
  2026-10-19T01:23:33Z` — the catch-up pull, which re-fetched the day after
  the Wazuh index had ingested more documents.
- Oct 17 is byte-identical (input sha unchanged) → the parser is deterministic.

**Implication:** the "identity check" at A5 must be a *re-run* identity check
(parser output on the same raw ⇒ same bytes), **not** a comparison against the
Oct-18 committed output hashes — those hashes are stale by construction once
the catch-up pull lands. The A5 manifest hashes the *current* raw + the
rebuilt outputs, which is what `freeze_manifest.py` does.

## 3. Blocker found — the calibration rule needs ≥ 2 sessions per cell

`calib_check --calib-rule last-per-cell` returned **FAIL**:

```
calib  : 1 session(s) | benign points: low=771, moderate=281, high=0
verdict: FAIL -- calib benign points low=771, moderate=281, high=0
short strata (< 40): high
```

**Mechanism** (`analysis/baseline.py::apply_rule`, "last-per-cell"): for each
cell keyed on `(technique, regime, agent)` the rule puts the **last** session
into calibration, but **only if the cell has ≥ 2 members**; singleton cells are
skipped (`skipped_singleton_cells`) and their single session goes to training.
With only rows 1–13 collected, exactly one cell has ≥ 2 members
(`t1548_002|low|win-ep-1`, n=3) → 1 calibration session → the `high` stratum
gets **0** benign calibration points.

**Projection on the full plan (rows 1–30):** every cell reaches n ≥ 2, so
`last-per-cell` selects one calibration session per cell and the `high` stratum
is covered (its three cells `t1548_003|high|ubuntu-ep-2`, `t1068|high|ubuntu-ep-2`,
`t1078|high|ubuntu-ep-1` each pick up their row 24/25/26). **A5 is expected to
PASS — but only if those rows arrive.**

Per-stratum load-bearing rows (the *first* row that lifts a cell to n ≥ 2):

| Stratum | Cells | Load-bearing rows |
|---|---|---|
| low | 4 | 16, 17, 18 (win-low already covered) |
| moderate | 4 | 20, 21, 22, 28 |
| high | 3 | **24, 25, 26** |

**Operational consequence (new):** if a night is missed, the *replacement* of
the affected row does **not** restore the cell — a replacement is a *new*
session, so it does lift the cell to n ≥ 2, but only if the original attempt
also produced a record. If a row is skipped entirely (batch never ran it),
that cell stays a singleton and the stratum loses its calibration session.

**Mitigations, in order of preference:**

1. **Preferred:** ensure rows 16–28 all run (the plan already schedules them);
   if a night is missed, the driver self-corrects by catching up, and any
   failed session is repeated as a replacement (the replacement counts toward
   the cell).
2. **Documented fallback (already in the harness):** `select_splits` already
   falls back to `last-per-regime` when *no* cell has ≥ 2 sessions. A
   *stratum-specific* fallback does not exist yet — it would need a code
   change (e.g. `last-per-cell:regime` for the short stratum only), which must
   be made **before** the A6 freeze, never after.
3. **Last resort:** the accepted pooled-shrinkage rationale (the checker
   itself names it: "accept only with a documented pooled-shrinkage rationale
   in the freeze record") — an explicit freeze-record entry, not a silent
   pass.

**Action items:**
- Re-run `calib_check.py --calib-rule last-per-cell` **after** the row-28
  collection and **before** the A6 freeze (it is already step 1c of the A5
  recipe — keep it there and do not skip it).
- Record the per-cell census in the freeze record (which cell contributed which
  calibration session), so the ≥ 40-per-stratum claim is auditable.
- If any of rows 16–28 is skipped, decide explicitly between mitigation 2
  (pre-freeze code change) and mitigation 3 (documented shrinkage) — **before**
  the freeze, never during it.

## 4. Second finding — excluded↔included window overlaps (benign, by design)

`audits.excluded_overlaps_included` lists two pairs:

| Excluded session | Included session | Nature |
|---|---|---|
| `20261018T025432-low-ep2-t1548_003` (M4 rehearsal) | `20261018T023957-low-ep2-t1548_003` | known Oct-18 rehearsal collision |
| `20261020T003941-low-win1-t1548_002` (row-12 original, QC 3.26) | `20261020T005726-medium-win1-t1548_002` (row 13) | **new**: the excluded win-low session's 180 s drain padding (`SESS_POST_MS`) extends 15 s into the next win-medium session's start |

Both are **window-boundary artifacts, not label collisions**: the per-day
`audit_malicious_in_excluded_window` is **0** on every day, i.e. no malicious
event was attributed inside an excluded window. No corpus effect. Documented
here so the A5 reviewer does not rediscover it as a surprise.

## 5. Runtime (for the 28 Oct window)

| Step | Observed (4 days / 503k events) |
|---|---|
| parser (4 days) | ~2 min |
| dataset | ~2 min |
| features `--build-vocab` (4 days) | ~20 min (the long pole) |
| calib_check | seconds |
| **total §1a–§1c** | **~25 min** (runsheet estimate 30–45 min — confirmed) |

The six condition runs (§2) were **not** exercised in this rehearsal — they
need the complete weeks 1–2 corpus (row 30) to be meaningful, and the
parallel analysis session is currently using `analysis/out/` for its own
read-only temporal-group ablation. Those runs stay on the 28 Oct checklist.

## 6. Side effect — the host rebooted during the rehearsal

The laptop rebooted at 11:51 EAT (user-initiated). This was the **first live
test of the boot hardening**:

- libvirt's own autostart brought all 4 VMs back automatically ✅
- the `@reboot` insurance fired at +45 s and **failed** ("failed to get domain"
  — the daemon had not yet loaded the domain list). Harmless (autostart
  covered it) but the fallback was useless. Fixed:
  `collection/vm-autostart.sh` now waits up to 5 min for libvirt to answer
  *and* to know the domains, then starts whatever is still down. Re-tested
  live (no-op path) ✅.
- Wazuh docker stack auto-restarted with the host ✅ (indexer answers,
  `Unauthorized` without credentials = expected).
