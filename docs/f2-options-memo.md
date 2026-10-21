# F2 — live Wazuh integration: options memo

**Status:** DRAFT for supervisor decision — 2026-10-20 12:45 EAT.
**Decision needed by:** before the A6 freeze (target **2026-10-28 12:00 EAT**), so
that anything that must be *frozen* (e.g. a scoring service artifact) is in
scope before the confirmatory test week.
**Owner:** SO2 — "Design, implement, integrate" (thesis §1.4, §3.7).
**Status today:** features + VSCT are built, documented and freeze-ready; the
**live path is not built** (`pipeline/` is empty; old PLAN.md W7 = "Wazuh
integration (scorer write-back)").

---

## 1. What the thesis asks for (§3.7)

Alert ingestion → scoring → calibrated decision → **enriched alert**
(broker + Python microservice + API write-back with ATT&CK annotations),
evaluated in the Wazuh alert pipeline. Pre-reg §8 additionally expects
operational numbers (p95 < 100 ms, ≥ 500 eps) — that is F3.

## 2. The three options

### Option A — Descope to an offline reference implementation + integration guide

*What:* a frozen, runnable **offline** scorer package that takes the same
event stream the live path would consume and emits the same decision +
enrichment, plus a document that specifies the live deployment (broker
subscription, API call, write-back payload) precisely enough to implement or
review.

*How much work:* ~1 working day. Reuses the frozen `analysis/` code
(`baseline.py` scoring contract) and the dataset's `rule_id` / `rule_level` /
ATT&CK technique fields. No new model, no new statistic, no change to the
frozen pipeline.

*What it satisfies:* the **methodological** part of SO2 (the scoring +
calibration + enrichment logic is implemented, reproducible, and specified);
it does **not** demonstrate the operational path.

*What it gives up:* the phrase "integrated into the Wazuh alert pipeline"
cannot be claimed literally; the write-back path is unmeasured (F3 reduces to
the scoring path only).

*Risk:* low. Nothing depends on it; it cannot contaminate the confirmatory
phase because it consumes no test-week decisions (it may read the test-week
stream only for *throughput* measurement, which is F3 and post-freeze).

### Option B — Minimal live write-back demo (recommended)

*What:* a **narrow, working** end-to-end path: a rule-level alert (or a
sampled subset of alerts) → broker → Python microservice that loads the
**frozen** scorer + frozen calibration ids → calibrated decision → **API
write-back adding ATT&CK annotations** to the alert. One technique path
(T1548.002 or T1078), one endpoint, a documented, replayable demo script.

*How much work:* ~2–3 working days (broker config + microservice + write-back
client + a demo runbook). This is the smallest thing that can honestly be
called "integrated into the Wazuh alert pipeline".

*What it satisfies:* SO2 literally (ingestion → scoring → calibrated decision
→ enriched alert), and it makes F3's write-back measurement possible
(p95 latency of the write-back path measured separately from the detection
path, as §8 requires).

*What it gives up:* it is a **demo**, not a production deployment: one
technique, one endpoint, low volume (it is not a sustained 500 eps pipeline).

*Risk:* moderate but manageable. Two sub-risks: (i) touching the Wazuh stack
must not disturb collection — the manager/API must be *additive* (a separate
rule/socket, no changes to the agent-side collection path); (ii) the microservice
must load the **frozen** artifacts only — the freeze manifest hash check runs
before every scoring call, so no test-week leakage and no post-freeze code
drift.

*Cost of failure:* if the demo cannot be made stable, it is abandoned and the
project falls back to Option A; the freeze is not touched either way, because
the demo consumes the frozen artifacts rather than producing them.

### Option C — Full live pipeline (broker + microservice + write-back + deployment guide + sustained-rate benchmark)

*What:* Option B plus a sustained-rate benchmark (≥ 500 eps end-to-end),
production hardening, full deployment & integration guide for the EDU SOC
environment, and the full F3 measurement set.

*How much work:* ~1–2 weeks. This is a second project, and it would run
*into* the confirmatory phase (the benchmark needs the frozen pipeline, and
the guide needs the final numbers).

*What it satisfies:* SO2 + SO4 in full.

*What it gives up:* it jeopardises the thesis timeline (Nov 4 → Nov 20 for
C1–C5 and D1/D2) for an engineering artifact that is **not** a statistical
claim.

*Risk:* high. **Not recommended** in the current window.

## 3. Comparison

| | A: descope | B: minimal demo (rec.) | C: full |
|---|---|---|---|
| SO2 claim | method only | **literal** (one path) | literal (production) |
| Effort | ~1 day | ~2–3 days | ~1–2 weeks |
| F3 (p95, eps) | scoring path only | detection + write-back paths | full |
| Timeline risk | none | low | **high** |
| Risk to collection | none | low (additive only) | moderate–high |
| Thesis D1/D2 story | "method + specification" | "method + working integration (scoped)" | "method + integration + deployment" |

## 4. Recommendation

**Option B (minimal live write-back demo)**, with **Option A as the fallback
and as the mandatory floor**:

- Option A is done either way (the offline reference implementation + guide
  is a prerequisite for the demo and a complete answer on its own).
- The demo is scoped to **one technique path, one endpoint, replayable** — it
  demonstrates the integration claim without a production-hardening project.
- Everything it touches is **post-freeze** and **read-only w.r.t. the frozen
  artifacts** (hash check before each scoring call).
- If the demo threatens the timeline at any point (hard checkpoint: the demo
  must be *running* before 2026-10-28 12:00 EAT), it is abandoned and the
  thesis claims the Option A scope.

**Fallback rationale (important for the record):** the thesis's confirmatory
core (SO1/SO3, RQ1/RQ2, contributions 1–3) does not depend on the live path.
If the live integration is not delivered, the correct defense position is a
**scope** deviation (deviation-table row 3) stating that the scoring +
calibration + enrichment logic is implemented, frozen and specified, while
the operational deployment is future work — not a claim that was tested and
failed.

## 5. Decision block (to be completed by the supervisor)

```
F2 decision:      [ ] A — descope        [ ] B — minimal demo (recommended)   [ ] C — full
Signature: ____________________   Date: ____________

If B: technique path ______   endpoint ______   demo-due date ______
Fallback trigger: demo not running by 2026-10-28 12:00 EAT -> revert to A
```

## 6. Consequences for the deviation table and the tracker

- Option A → deviation-table row 3 becomes `limitation` (scope descoped);
  row 4 (F3) reduces to the scoring path.
- Option B → row 3 becomes `declared` (integration demonstrated, scoped);
  row 4 gains the write-back latency measurement.
- Option C → rows 3 and 4 close outright; D1 gains a deployment-guide section.

Related: `docs/thesis-alignment.md` §F (F2/F3), `docs/remaining-work.md` §F,
`docs/deviation-table.md` rows 3–4, `docs/limitations-inventory.md`
(operational limitations), `PLAN.md` W7 (the original, now superseded, slot).
