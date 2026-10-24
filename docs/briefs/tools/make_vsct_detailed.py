#!/usr/bin/env python3
"""Build the VSCT DETAILED progress report (DOCX). Reuses styling helpers
from make_vsct_brief.py. Outputs to ~/Downloads and ~/vsct-lab/docs/briefs/.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/tmp/opencode")
from make_vsct_brief import (  # noqa: E402
    run_fmt, add_p, heading, hr, shade, set_borders, repeat_header,
    set_row_cantsplit, fill_cell, make_table,
    NAVY, GREEN, ORANGE, GRAY, LGRAY,
)
from docx import Document  # noqa: E402
from docx.shared import Pt, Cm, RGBColor  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402


def H(doc, text):
    p = heading(doc, text)
    p.paragraph_format.keep_with_next = True
    return p


def add_footer(doc):
    f = doc.sections[0].footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = f.add_run("VSCT detailed progress report · 19 October 2026 · page ")
    run_fmt(r, size=8, color=LGRAY)
    r2 = f.add_run()
    run_fmt(r2, size=8, color=LGRAY)
    for el in (("begin", None), (None, " PAGE "), ("end", None)):
        if el[0] is not None:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), el[0])
            r2._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = el[1]
            r2._r.append(it)


def build(out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)

    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11)
    st.paragraph_format.line_spacing = 1.12
    st.paragraph_format.space_after = Pt(5)
    try:
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    except Exception:
        pass

    # ---------------- Title block ----------------
    add_p(doc, [("VSCT Thesis — Detailed Progress Report", True, False, NAVY)],
          size=16, space_after=2, line=1.0)
    add_p(doc, [("Reducing False Negatives in Wazuh-Based Threat Detection: "
                 "A Volume-Adaptive Machine Learning Framework for Stealthy "
                 "Privilege Escalation Attacks", False, True, GRAY)],
          size=10.5, space_after=3, line=1.05)
    add_p(doc, [("Work performed to date — controlled testbed, official "
                 "collection, and analysis build", False, True, None)],
          size=11, space_after=2, line=1.05)
    add_p(doc, [("Candidate: Zekarias Nigusu   ·   Supervisor: [name withheld], "
                 "PhD   ·   19 October 2026", False, False, None)],
          size=10.5, space_after=1)
    add_p(doc, [("Companion document to the 3-page Progress Brief (same date). "
                 "Status figures as of 05:35 UTC.", False, False, LGRAY)],
          size=9, space_after=2)
    hr(doc)

    # ---------------- 1. Executive summary ----------------
    H(doc, "1. Executive summary")
    for b in [
        [("Testbed built and operational. ", True),
         "Wazuh v4.14.9 single-node (manager, indexer, dashboard) with two "
         "Ubuntu 22.04 endpoints, one Windows 11 Enterprise endpoint and a "
         "dedicated attack-runner VM. Four stealthy privilege-escalation "
         "techniques (T1548.003, T1068, T1078 on Linux; T1548.002 on Windows) "
         "are instrumented and verified end-to-end from execution to archived "
         "evidence."],
        [("Protocol approved and frozen. ", True),
         "Pre-registration v1.0 approved and frozen on 18 October (SHA-256 "
         "b4dae188…): conditions C1–C5, primary endpoint, decision rule, power "
         "analysis. A single pre-test-week clarification is appended to the "
         "§10 deviation log."],
        [("Official collection underway — about three weeks ahead of the "
          "baseline plan. ", True),
         "Rows 1–7, the two high-regime replacements, and the Windows row-8 "
         "repeat 2 are verified (repeat 2: QC 1.56 eps OK, evidence 8/1/3, "
         "05:23 UTC — after the first row-8 attempt was excluded on volume, "
         "3.89 eps post-servicing churn). 42 of ~165 planned executions; every "
         "accepted execution marker-verified in the archives."],
        [("Analysis pipeline built and cross-verified. ", True),
         "Steps 1–5 (parser → labels → features → conditions → paired "
         "statistics) are implemented, independently reproduced and "
         "deterministic (byte-identical re-runs). Code freeze before session "
         "#31 (~26–28 Oct); test week (rows 31–45) scored once, late Oct–"
         "early Nov."],
        [("Reliability demonstrated. ", True),
         "Two silent instrumentation failures (Linux audit stream disabled by "
         "an unattended upgrade; Windows interactive session cleared by "
         "servicing) were caught by the daily verification gate, root-caused "
         "and repaired the same day, with permanent guards added — no valid "
         "data affected."],
        [("Decision requested today: ", True),
         "live Wazuh integration scope for SO2 — minimal live demonstration "
         "vs documented descope (§11)."],
    ]:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    # ---------------- 2. Testbed ----------------
    H(doc, "2. Testbed and environment (built and operational)")
    add_p(doc, ["On a Linux Mint host (8 threads, 23 GB RAM), a virtualised "
                "lab runs on the 192.168.122.0/24 NAT network: a Wazuh "
                "single-node stack in Docker (v4.14.9) with the stock ruleset "
                "— no custom rules; the stock detection layer is precisely "
                "what the study measures — plus four VMs (below). Raw "
                "telemetry is exported daily to immutable archives."],
          size=10.5, space_after=4, line=1.1)
    make_table(doc, [3.2, 3.2, 9.1], [
        ["VM", "OS & resources", "Role & instrumentation"],
        ["ubuntu-ep-1\n(192.168.122.11)", "Ubuntu 22.04 · 2 GB",
         "T1078 target. Benign workload (nginx + system logger), auditd with "
         "targeted watches; Wazuh agent shipping Security/audit + application "
         "logs."],
        ["ubuntu-ep-2\n(192.168.122.12)", "Ubuntu 22.04 · 2 GB",
         "T1548.003 and T1068 target. Same workload and telemetry design as "
         "ubuntu-ep-1."],
        ["attack-runner\n(192.168.122.20)", "Linux · 2 GB",
         "Attack orchestrator + four technique playbooks; stamps execution "
         "labels (timestamps, return codes, repetition numbers)."],
        ["win-ep-1\n(192.168.122.31)", "Windows 11 Enterprise eval 26H2 · 4 GB",
         "T1548.002 target. Channels: Security, System, Application, "
         "PowerShell 4104, OpenSSH, Schtasks, Defender; Wazuh agent Active. "
         "No Sysmon (documented deviation)."],
    ], size=9.5)

    add_p(doc, [("Automation and measurement tooling built for the study "
                 "(all scripted; no undocumented manual steps):", True)],
          size=10.5, space_before=6, space_after=3)
    make_table(doc, [4.6, 10.9], [
        ["Tool", "Purpose"],
        ["run-day.sh · week-plan.tsv · state.json",
         "Frozen official collection driver: selects the next n sessions by "
         "pacing, runs one at a time, pulls archives, advances state; runs "
         "unattended nightly via cron (00:30 UTC)."],
        ["collect.py",
         "Single-session driver: benign load + scheduled attack executions + "
         "self-QC (stratum gate); single-instance session lock; Windows "
         "support."],
        ["measure.py",
         "Measured events-per-second from the archives (used by QC; strata "
         "are assigned from measurement, never from request)."],
        ["pull-archives.py",
         "Daily frozen export of the raw archives to data/raw/YYYY-MM-DD/ "
         "(NDJSON.gz + SHA-256 manifest); archives are immutable."],
        ["verify-day.py",
         "Per-execution evidence verification against the archives over the "
         "pre-registered padded window [t0−10 s, t1+30 s] using "
         "technique-specific markers."],
        ["mark-verified.py · sync-labels.sh",
         "Propagates verification to the runner and back with SHA-256 "
         "equality check between runner and host label files."],
        ["audit-guard.sh",
         "Daily guard (installed after the audit incident): re-enables kernel "
         "auditing, refills the vsct audit rules, emits a benign probe event, "
         "logs status."],
        ["export-dataset.py",
         "Derived browsable CSV exports (one row per event; attack-evidenced "
         "rows flagged) for inspection and sharing; raw archives untouched."],
        ["collect-day.py",
         "Pilot/rehearsal driver; by design refuses the confirmatory phase "
         "(safety hardening after the 18 Oct rehearsal collision)."],
    ], size=9.5)

    # ---------------- 3. Attack emulation ----------------
    H(doc, "3. Attack emulation and instrumentation")
    add_p(doc, ["Four techniques were implemented as stealthy, "
                "single-command execution profiles with dedicated "
                "instrumentation, so every execution leaves verifiable "
                "evidence in the raw archives:"],
          size=10.5, space_after=3, line=1.1)
    make_table(doc, [2.5, 2.7, 10.3], [
        ["Technique", "Target", "Mechanism & verified evidence"],
        ["T1548.003\n(sudo abuse)", "ubuntu-ep-2",
         "Abuse of cached sudo credentials; targeted audit watch "
         "vsct_finance. Verified magnitude: 4 evidence markers per "
         "execution."],
        ["T1068\n(SUID)", "ubuntu-ep-2",
         "Privilege escalation via a SUID-path binary; audit keys "
         "vsct_suid (×2) + backup-helper (×5)."],
        ["T1078\n(service account)", "ubuntu-ep-1",
         "Use of a service account's credentials; svc-backup "
         "authentication chain ≈33 archived docs per execution."],
        ["T1548.002\n(UAC bypass)", "win-ep-1",
         "fodhelper auto-elevation chain: interactive scheduled-task "
         "positioning → medium-integrity agent → fodhelper → "
         "high-integrity payload reading an admin-only file; chain "
         "confirmed in the Security channel (medium 4688 → fodhelper → "
         "HIGH 4688), plus proof file."],
    ], size=9.5)
    add_p(doc, ["Engineering notes: the Windows endpoint was prepared for "
                "deterministic attack viability (endpoint AV auto-remediation "
                "disabled — documented; out of scope for a Wazuh-detection "
                "study), and a telemetry-policy experiment showed that "
                "blanket execve auditing inflated the low regime ≈14× — "
                "policy reverted to targeted watches (feeds the method "
                "chapter's deployment lessons)."],
          size=10, space_before=4, space_after=3, line=1.1)

    # ---------------- 4. Load & calibration ----------------
    H(doc, "4. Benign load generation and calibration")
    add_p(doc, ["Each endpoint runs a benign workload generator emulating "
                "production traffic (nginx/web logs, system activity; "
                "process/command emitter on Windows). Rates are measured from "
                "the archives, not assumed — the volume stratum of every "
                "session is assigned from measurement."],
          size=10.5, space_after=3, line=1.1)
    make_table(doc, [3.5, 3.8, 4.0, 4.2], [
        ["Regime (requested rate)", "Linux (measured)", "Windows (measured)",
         "Notes"],
        ["Low (0.5 eps requested)", "1.35 eps", "1.05 eps",
         "Official sessions measured 1.16–1.71 eps across endpoints."],
        ["Moderate (10 / 8 eps requested)", "23.5 eps", "15.49 eps",
         "Official Linux sessions measured 22.8–23.0 eps."],
        ["High (60 eps requested)", "136.1 eps", "not produced",
         "Windows ingest saturates ≈20–25 eps → no high stratum on Windows "
         "(pre-registration §3)."],
    ], size=9.5)
    add_p(doc, ["Windows engineering: the load generator was rebuilt (C# "
                "emitter) after discovering process-spawn ceilings, "
                "detached-process job-object termination and under-load "
                "query latency; two tool bugs were caught by test-before-"
                "trust and fixed before any calibration series was "
                "accepted. QC gates: automatic stratum check per session, "
                "plus an expected-rate sanity check (a half-rate high "
                "session signals a missing audit cascade)."],
          size=10, space_before=4, space_after=3, line=1.1)

    # ---------------- 5. Protocol ----------------
    H(doc, "5. Experimental protocol (approved and frozen)")
    add_p(doc, ["Pre-registration v1.0 — approved by the supervisor and "
                "frozen on 18 October 2026 (SHA-256 b4dae188aefecbd4…; "
                "hash sidecar in docs/pre-registration.sha256). One "
                "pre-test-week clarification (benign-only calibration "
                "quantiles) is appended to the §10 deviation log with its own "
                "recorded hash; nothing else changed. Design: 45 sessions "
                "over ~21 nightly runs (~3 weeks); weeks 1–2 train, week 3 "
                "(rows 31–45) is the test week, collected with the same "
                "tooling and scored exactly once."],
          size=10.5, space_after=4, line=1.1)
    make_table(doc, [3.2, 3.2, 4.3, 4.8], [
        ["Technique", "Endpoint", "Sessions per week",
         "Planned executions per regime (3 weeks)"],
        ["T1548.003", "ubuntu-ep-2", "1 per regime (K=5)", "15"],
        ["T1068", "ubuntu-ep-2", "1 per regime (K=5)", "15"],
        ["T1078", "ubuntu-ep-1", "1 per regime (K=5)", "15"],
        ["T1548.002", "win-ep-1", "5 low (K=1) + 1 moderate (K=5)",
         "15 low / 15 moderate"],
    ], size=9.5)
    add_p(doc, ["Sizing exceeds the thesis targets: ≥12 executions required "
                "per technique×regime → 15 planned (~165 total vs the ~100 "
                "target); the ≥60,000-event labeled corpus is already "
                "exceeded on week-1 data (~70k scored events). Strata (from "
                "measured volume): low < 2 · moderate 2–50 · high ≥ 50 eps. "
                "Conditions C1–C5 isolate the two design factors: feature set "
                "(static vs temporal/behavioral) and thresholding (global vs "
                "volume-stratified conformal); C4 is the proposed framework "
                "(VSCT) and the primary comparison is C4 vs C1 at the matched "
                "aggregate 5% false-positive budget (per-stratum-matched "
                "reading co-reported): Δ = 1 − FNR_C4(low)/FNR_C1(low). "
                "Decision rule: ≥50% success / ≥25% partial with one-sided "
                "McNemar p < 0.05 and 95% bootstrap CIs; prospective power "
                "analysis in Appendix A. Exclusions: pilot/calibration/"
                "rehearsal sessions and QC-failed sessions (repeated "
                "same-cell per §3); no collection-side change at the "
                "week-2→3 boundary."],
          size=10, space_before=4, space_after=3, line=1.1)

    # ---------------- 6. Collection ----------------
    H(doc, "6. Collection execution to date")
    add_p(doc, ["The official driver has completed four nightly runs since "
                "18 October. Sessions run one at a time with a 30 s gap; "
                "each session ends with automatic stratum QC; archives are "
                "pulled and frozen daily; state advances automatically "
                "(current: runs_done = 4, next_index = 11). Sessions 1–7, "
                "the two high-regime replacements and the Windows row-8 "
                "repeat 2 are fully verified; the first row-8 attempt (repl. "
                "1) ran clean (rc=0) but missed the volume gate and was "
                "excluded and repeated per protocol:"],
          size=10.5, space_after=3, line=1.1)
    make_table(doc, [5.9, 3.6, 1.6, 4.4], [
        ["Session", "Cell", "eps", "Status"],
        ["20261018T023957-low-ep2", "low · T1548.003", "1.37", "5/5 verified"],
        ["20261018T031914-low-ep1", "low · T1078", "1.16", "5/5 verified"],
        ["20261018T035020-low-ep2", "low · T1068 (repeat)", "1.21",
         "5/5 verified"],
        ["20261018T040847-low-win1", "low · T1548.002", "1.55", "1/1 verified"],
        ["20261018T042833-medium-ep2", "moderate · T1548.003", "23.00",
         "5/5 verified"],
        ["20261018T044616-medium-ep2", "moderate · T1068", "22.86",
         "5/5 verified"],
        ["20261018T050400-medium-ep1", "moderate · T1078", "22.83",
         "5/5 verified"],
        ["20261019T032106-high-ep2", "high · T1548.003 (repl.)", "134.08",
         "5/5 verified"],
        ["20261019T033839-high-ep2", "high · T1068 (repl.)", "134.04",
         "5/5 verified"],
        ["20261019T044126-low-win1", "low · T1548.002 (repl. 1)", "3.89",
         "excluded (out-of-stratum); repeated"],
        ["20261019T050441-low-win1", "low · T1548.002 (repeat 2)", "1.56",
         "1/1 verified — row 8 covered"],
    ], size=9)

    add_p(doc, [("Excluded sessions (recorded or being recorded in "
                 "labels/exclusions.jsonl; each replaced per protocol):",
                 True)],
          size=10, space_before=5, space_after=2)
    make_table(doc, [5.4, 10.1], [
        ["Session", "Reason & disposition"],
        ["20261018T030132-low-ep2 (original)",
         "QC 2.51 eps out-of-stratum (concurrent rehearsal load) → excluded; "
         "repeated the same day at 1.21 eps (verified)."],
        ["3 rehearsal sessions (18 Oct)",
         "Excluded by design (pilot phase; pre-registration §3)."],
        ["20261019T003001-low-win1 (original)",
         "No interactive session — servicing cleared autologon; rc=1 → "
         "Windows fix applied; replacement ran today."],
        ["20261019T004756-high-ep2 (original)",
         "Zero archive evidence (audit outage); QC half-rate 67.3 → "
         "replacement verified at 134.08 eps."],
        ["20261019T010539-high-ep2 (original)",
         "Zero archive evidence (audit outage); QC half-rate 67.5 → "
         "replacement verified at 134.04 eps."],
        ["20261019T044126-low-win1 (replacement 1)",
         "Attack execution rc=0 (chain fired) but session volume 3.89 eps — "
         "out-of-stratum (post-reboot servicing churn) → excluded; repeat 2 "
         "passed (QC 1.56 eps OK, evidence verified)."],
    ], size=9)
    add_p(doc, [("Raw archives (frozen daily exports, immutable; manifest "
                 "with SHA-256):", True)],
          size=10, space_before=5, space_after=2)
    make_table(doc, [2.6, 2.4, 2.6, 7.9], [
        ["Date", "Docs", "Size", "SHA-256 (prefix) & note"],
        ["17 Oct", "254,860", "16.5 MB", "482dcfdf… — pilot + pre-launch work"],
        ["18 Oct", "99,610", "7.5 MB",
         "5502db71… — day-1 close snapshot was 81,856; refreshed by the "
         "next scheduled pull"],
        ["19 Oct", "132,290", "3.9 MB",
         "87ed4f60… — partial; refreshes again tonight (includes today's "
         "replacements)"],
    ], size=9)
    add_p(doc, ["Coverage: rows 1–10 covered and all verified (rows 8–10 via "
                "same-day replacements and the settled-endpoint repeat 2). "
                "Next automatic batch tonight (00:30 UTC): rows 11–13 — the "
                "first high-regime T1078 session plus two Windows sessions.",
                ],
          size=10, space_before=4, space_after=3, line=1.1)

    # ---------------- 7. Incidents ----------------
    H(doc, "7. Reliability: incidents, repairs and guards")
    add_p(doc, ["Reliability engineering has been part of the build itself — "
                "including the Windows endpoint's first deliberate reboot "
                "(sshd service and Defender-persistence repairs, captured in "
                "a bespoke runbook). The four incidents below were each "
                "detected by the project's own verification gates:"],
          size=10.5, space_after=3, line=1.1)
    make_table(doc, [3.4, 12.1], [
        ["Incident", "Root cause → repair → permanent guard → impact"],
        ["Rehearsal collision\n(18 Oct)",
         "A rehearsal session ran concurrently on the same endpoint, "
         "inflating measured volume out of stratum (2.51 eps). → Session "
         "excluded and repeated the same day (1.21 eps, verified). Guard: "
         "single-instance session lock in collect.py; the pilot driver "
         "refuses the confirmatory phase. Impact: none on valid data."],
        ["Orchestrator killed mid-batch (18 Oct)",
         "The interactive agent server restarted and killed the batch "
         "driver; the in-flight session survived as an orphan and completed "
         "correctly (rc=0; QC 1.55; record written). → Recovery procedure "
         "documented; batches now launch detached (setsid) so future "
         "restarts cannot interrupt them. Impact: none (no data loss)."],
        ["Linux audit stream silently disabled\n(18–19 Oct)",
         "The nightly unattended upgrade triggered a systemd re-exec; "
         "systemd-journald cleared the kernel audit flag on both Linux "
         "endpoints → sessions ran rc=0 but produced no audit evidence; "
         "detected by daily verification (zero markers; half-rate volume "
         "67 vs ~136 eps). → Auditing re-enabled; auto-upgrades masked on "
         "all VMs; new daily audit-guard job; expected-rate QC check. "
         "Impact: 2 sessions excluded and repeated (134.1/134.0 eps, "
         "verified)."],
        ["Windows interactive session cleared\n(18–19 Oct)",
         "A Windows Update servicing restart cleared the autologon → no "
         "interactive session at run time → the UAC-bypass chain could not "
         "fire (rc=1; QC 2.13). → Autologon restored; Windows Update "
         "frozen; reboot + post-boot health check + mechanism repro "
         "passed. First replacement (19 Oct): attack chain fired (rc=0) but "
         "post-reboot churn kept the session out-of-stratum (3.89 eps) → "
         "excluded; repeat 2 passed once the endpoint settled (QC 1.56 eps "
         "OK, evidence verified 8/1/3); pre-run guard being extended. "
         "Impact: original and replacement 1 excluded; row 8 covered "
         "19 Oct 05:23 UTC."],
    ], size=9.5)

    # ---------------- 8. Labels ----------------
    H(doc, "8. Labels, evidence and data quality")
    for b in [
        [("Labeling is orchestrator-stamped and machine-verified: ", True),
         "every session record (measured eps, loadgen summary) and every "
         "execution record (return code, repetition number, timestamps) "
         "lands in the labels files; acceptance requires technique-specific "
         "marker evidence inside the pre-registered padded window. Closed "
         "collection days are never hand-edited (corrections go to a "
         "separate fixups file)."],
        [("Current ledger: ", True),
         "84 execution records; 54 capture-verified. Every execution of an "
         "accepted session is verified end-to-end (42/42 completed, including "
         "the Windows repeat 2). The unverified remainder belongs to excluded "
         "pilot / rehearsal / failed sessions, by design."],
        [("Reproducible data chain: ", True),
         "daily archive exports carry SHA-256 manifests; runner and host "
         "label files are compared by hash after every sync; derived CSVs "
         "for inspection cover 486,760 events (17–19 Oct), of which 57,338 "
         "rows carry attack evidence (997 direct marker rows; the rest are "
         "in-window rows)."],
        [("The measured false-negative premise is on record: ", True),
         "with the stock ruleset, the attacks raise no elevated alerts "
         "(baseline 18 Oct: 12,007 alerts, 98.8% level 3; attack windows "
         "contain only ambient level-3 noise) — the evidence exists only "
         "in the raw archives. This is the gap the study quantifies and "
         "targets."],
    ]:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    # ---------------- 9. Analysis pipeline ----------------
    H(doc, "9. Analysis pipeline (Steps 1–5, built and cross-verified)")
    make_table(doc, [2.9, 12.6], [
        ["Step", "What it delivers & validation"],
        ["1 · Canonical parser",
         "Endpoint-only canonical event stream from the frozen archives; "
         "dedupe by document id; deterministic output; enforced identity "
         "(raw = kept + skipped + dup + malformed). Day-1 slices: "
         "252,695/254,860 and 80,731/81,856 documents kept; zero "
         "duplicates/malformed."],
        ["2 · Dataset builder",
         "The labeled event stream: execution windows [t0−10 s, t1+30 s]; "
         "trailing-5-minute measured strata; inclusion = official ∩ "
         "QC-pass ∩ non-rehearsal (excluded windows dropped — no benign "
         "sampling from them). Validated: 7 sessions / 31 executions / 0 "
         "zero-event executions; Oct-18 stream counts identity enforced in "
         "code (18,698 malicious, 53,124 benign, 6,777 excluded-session, "
         "2,132 pre-collection)."],
        ["3 · Features",
         "154-key feature space: static snapshot features (rule level, "
         "groups, decoder, entity fields) plus per-entity 60-second "
         "temporal/behavioral features (counts, EWMA deviation z-scores, "
         "bounded behavioral sequences such as sudo → exec → sensitive-file "
         "access); deterministic vocabulary artifact."],
        ["4 · Condition harness",
         "C1–C5 + Isolation Forest comparator; session-level disjoint "
         "splits with the calibration slice reserved first; finite-sample "
         "split-conformal thresholds at the 5% FP ceiling (Mondrian "
         "per-stratum; N_min = 40 pooled shrink + flag; strict '>' "
         "decisions). Dev-validated on week-1 slices: 46,814 train / 23,137 "
         "calibration events; C1 calibration FP exactly 5.0%; all six "
         "conditions run clean."],
        ["5 · Evaluation",
         "Paired comparison on the identical event stream (doc-id-verified "
         "alignment); Δ = 1 − FNR_treat(low)/FNR_base(low); one-sided exact "
         "McNemar; 95% bootstrap CIs; per-stratum and per-technique tables; "
         "achieved FP vs the ceiling; precision/recall/F1/PR-AUC. Smoke-"
         "tested on the week-1 calibration slice (numbers reconcile with "
         "the condition reports; dev-only until the freeze)."],
    ], size=9.5)
    add_p(doc, ["Reproducibility and freeze readiness: an independent "
                "cross-verification reproduced all six conditions with "
                "identical inputs/vocab/parameters and identical statistics; "
                "a determinism audit pinned the Random Forest to a single "
                "thread after machine-epsilon variation was found, and "
                "verified byte-identical re-runs. Environment is pinned "
                "(Python 3.12; numpy 2.5.4; scikit-learn 1.9.1; xgboost "
                "3.4.1; scipy 1.18.1). The freeze package is ready — the "
                "exact run recipe (with a leakage guard pinning the "
                "calibration and test session ids), a calibration-size "
                "checker (≥40 benign points per stratum), and a manifest "
                "tool that hashes every analysis artifact. Of the six "
                "freeze-review decisions, four are settled; the remaining "
                "two (final calibration rule; row-30/31 pacing decision) "
                "close in the ~25 Oct window. Code freezes before session "
                "#31."],
          size=10, space_before=4, space_after=3, line=1.1)

    # ---------------- 10. Documentation ----------------
    H(doc, "10. Documentation, governance and thesis alignment")
    for b in [
        [("Governance: ", True),
         "frozen pre-registration + hash chain; append-only §10 deviation "
         "log; immutable raw archives; label fixup policy; every change "
         "log to collection/CHANGELOG.md."],
        [("Live documents: ", True),
         "PLAN.md (milestones & journal); docs/collection-plan.md "
         "(operations); docs/analysis-schema.md (Steps 1–5 contracts); "
         "docs/run-recipe.md (freeze/test commands); docs/remaining-work.md "
         "(full tracker); docs/thesis-alignment.md (objective-by-objective "
         "mapping of the thesis); docs/limitations-inventory.md (21 "
         "source-referenced entries); docs/method-chapter-outline.md "
         "(section-by-section drafting spec); labels schema; Windows "
         "runbook."],
        [("Thesis alignment: ", True),
         "SO1/SO3 and RQ1/RQ2 plus contributions 1–3 are fully "
         "instrumented and on track; open items are tracked (F1 secondary-"
         "analysis reconciliation due before the freeze; F2 integration "
         "decision — today; F3 operational feasibility and deployment "
         "guide — post-freeze; F4 deviation table; F5/F6 release and "
         "publication). A ten-item deviation seed table is prepared for the "
         "thesis."],
        [("Engineering hygiene: ", True),
         "version-controlled repository with atomic commits (private "
         "remote); routine workspace checks; credential scrub scheduled "
         "before any public release."],
    ]:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    # ---------------- 11. Position ----------------
    doc.add_page_break()
    H(doc, "11. Current position, next steps and decision requested")
    for b in [
        [("Position: ", True),
         "testbed and instrumentation complete and operational; rows 1–10 "
         "collected and verified (~22% of rows, ahead of the baseline plan); "
         "analysis pipeline freeze-ready; confirmatory results gated by "
         "design on the test week."],
        [("Critical dates: ", True),
         "A5 corpus rebuild ~25 Oct → code freeze by ~26–28 Oct (before "
         "session #31) → test week (rows 31–45) late Oct–early Nov → "
         "confirmatory results → November: method and results chapters, "
         "deviation table."],
        [("Decision requested today (SO2): ", True),
         "(a) minimal live demonstration — a small scoring service "
         "consuming alerts and writing back enriched alerts via the Wazuh "
         "API (recommended if ~1 week of part-time effort is available "
         "after the freeze); or (b) documented descope — offline reference "
         "implementation plus an integration/deployment guide, recorded in "
         "the deviation table. Neither option touches the frozen "
         "confirmatory analysis."],
        [("Monitoring: ", True),
         "Windows endpoint reliability (fix now validated end-to-end; "
         "tonight's batch is Windows-heavy), silent telemetry (daily guard "
         "+ rate sanity), and freeze-window discipline (prep staged)."],
    ]:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    add_p(doc, [("Sources: the repository documents listed in §10; all "
                 "figures are reproducible from the labels/ records, "
                 "archive manifests and analysis reports.",
                 False, True, LGRAY)],
          size=8.5, space_before=6, space_after=0, line=1.05)

    add_footer(doc)
    doc.core_properties.title = ("VSCT Thesis — Detailed Progress Report "
                                 "(19 Oct 2026)")
    doc.core_properties.author = "Zekarias Nigusu"
    doc.save(out_path)
    print("saved:", out_path)


if __name__ == "__main__":
    base = os.path.expanduser("~/Downloads")
    build(os.path.join(base, "VSCT_Detailed_Progress_Report_2026-10-19.docx"))
    briefs = os.path.expanduser("~/vsct-lab/docs/briefs")
    os.makedirs(briefs, exist_ok=True)
    build(os.path.join(briefs, "2026-10-19-detailed-progress-report.docx"))
