# D2 — limitations inventory (draft)

**Status:** draft v0 (2026-10-19). Compiles the limitations already
documented across the project into one inventory for the results chapter
(D2). Each entry: what is limited → evidence (source) → how it is handled in
the thesis. Nothing new is decided here; entries are updated as new findings
surface (post-A5, post-test-week).

## Measurement / data layer

1. **Unit = archived document, not logical event.** Linux audit arrives on
   two ingest paths (audit.log/`auditd` + journald, misdecoded as
   `solaris_bsm`), ~95.8 % logical overlap on Oct 18; both copies count as
   separate events per pre-registration §2 (unit = document).
   *Source:* analysis-schema.md §Data notes. *Handled:* identical for every
   condition (paired design); `dual_audit` flag reserved for secondary
   sensitivity analyses only.
2. **Strata are measured, not requested.** The trailing-5-min rate includes
   the attack's own churn: medium sessions show a low-stratum lead-in ramp;
   the Windows low execution self-elevates part of its window (249 low / 146
   moderate of 395 window events). *Source:* schema §Data notes; dataset
   validation. *Handled:* reported as measurement characteristics; strata
   identical across conditions.
3. **Ingestion ceiling on Windows** (~20–25 archived eps) → no Windows high
   stratum; high-stratum characterization rests on Linux techniques;
   T1548.002 covers low + moderate only. *Source:* PLAN 2026-10-17 entry;
   pre-registration §3. *Handled:* documented design consequence; noted in
   per-technique comparisons (platform confound).
4. **Partial source-time coverage** (`ts_src` 27.4 % on Oct 18; journald
   lines carry no epoch). Ingestion time is the analysis key; clock skew is
   absorbed by label padding (pre-registration §2). *Handled:* diagnostic
   field only.
5. **Decoder anomalies preserved as observed** (e.g. journald audit lines
   decoded as `solaris_bsm`, docs with no decoder). *Source:* schema §Data
   notes. *Handled:* features consume decoder/location as-is — part of the
   measured reality.
6. **High-rate integrity depends on the audit pipeline staying up.**
   Unattended upgrades cleared the kernel audit flag on both Linux VMs
   (2026-10-18 ~06:36Z); sessions #9/#10 have zero archive evidence → they
   are being replaced (B3). *Handled:* audit-guard (daily), upgrades masked,
   QC expected-rate sanity added; documented in CHANGELOG/tracker.
   *(Ops limitation — listed for completeness of the record.)*

## Design / statistics

7. **Event-level inference ignores clustering.** Events within executions
   and sessions are correlated; the power analysis, McNemar, and bootstrap
   are event-level per pre-registration §8. *Handled:* reported as a stated
   inference level; cluster-robust variants = future work.
8. **Per-technique inference is observational across regimes/platforms.**
   Techniques map to platforms and regimes unevenly by design (T1548.002 =
   Windows-only; execution counts differ per cell). *Handled:* secondary and
   descriptive; the primary endpoint is the pooled low-volume stratum.
9. **Tie-block conservativeness.** Finite-sample conformal threshold + strict
   `>` + discrete learner scores: the k-th order statistic can sit inside an
   exact tie block, so achieved FP can undershoot τ (observed: moderate
   stratum 1.05 % in a dev run). *Source:* schema §Step 4. *Handled:*
   documented measurement characteristic (conservative side of the ceiling),
   reported per run.
10. **Small-stratum shrinkage.** Strata with < 40 benign calibration points
    fall back to the pooled threshold (flagged in run reports). *Handled:*
    adequacy of the frozen calibration slice checked on the real corpus
    (`analysis/calib_check.py`, A6).
11. **Benign scope excludes idle periods.** Only in-session benign events are
    scored (decided pre-freeze); a deployment-scope FP estimate (including
    idle traffic) is future work. *Source:* remaining-work §A6 idle-benign
    decision. *Handled:* FP statements are scoped to the session stream.
12. **Secondary multiplicity.** One pre-registered primary test;
    per-stratum/per-technique comparisons are descriptive without an alpha
    budget. *Handled:* p-values reported without "significance" claims for
    secondaries.
13. **Power shortfalls possible.** Low-volume labeled-event counts may land
    below the Appendix A targets; observed per-session counts update the
    pre-registration statement **before** the test week. *Handled:* reported
    as a power limitation rather than concealed.

## Operational (collection)

14. **Windows T1548.002 depends on the labadmin interactive console session**
    (autologon); the row-#8 attempt failed mid-chain (rc=1). *Handled:*
    runbook checks + replacement (B3); fragility noted in D2.
15. **Pull-failure FAIL gap (E3).** Pull errors do not mark the run failed
    (hash-locked driver trade-off); same-day idempotent repair via
    `pull-archives.py --date`. *Handled:* documented; daily manifest checks.
16. **Replacement convention (E2).** Failed sessions are replaced manually
    with exclusion bookkeeping + rep-counter voiding; the 45-row plan stays
    hash-fixed. *Handled:* documented procedure (applied to rows 8–10).
17. **Pacing boundary risk** (rows 30/31 in one nightly batch). *Handled:*
    decision scheduled in the A5 window (remaining-work §A6).

## Reproducibility / tooling

18. **Learner determinism.** sklearn RF at `n_jobs=-1` varied at machine
    epsilon (max 2.2e-16, zero decision changes) → RF/IF pinned to
    `n_jobs=1`; XGBoost `hist` was already byte-stable. *Source:* independent
    cross-verification 2026-10-18. *Handled:* resolved; byte-identical
    re-runs verified; frozen in A6.
19. **Environment drift.** Pinned venv (`analysis/requirements.txt`); the A6
    manifest hashes code + requirements + vocabulary + params. *Handled:*
    A6 freeze record (`docs/analysis-code.sha256`).

## Scope / validity

20. **Single lab, three endpoints, synthetic volumes.** Regimes are
    loadgen-calibrated; four techniques; ~3 weeks of collection. External
    validity (real enterprise volume mixes, other privilege-escalation
    techniques) is limited — stated as scope, not generalized beyond the
    testbed.
21. **Stock-ruleset context.** The ML layer is evaluated on top of an
    environment where the stock Wazuh ruleset produces near-zero attack
    alerts (the motivating setting); end-to-end rule-engine comparison is
    out of scope except as described in the motivation chapter.

---

*Sources:* `docs/analysis-schema.md`, `docs/collection-plan.md`,
`docs/pre-registration.md` (§2/§3/§7/§8 + §10 log), `docs/remaining-work.md`,
`collection/CHANGELOG.md`, `PLAN.md`.
