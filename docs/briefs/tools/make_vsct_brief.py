#!/usr/bin/env python3
"""Build the VSCT supervision progress brief (DOCX, EDF-ish styling).

Outputs to ~/Downloads and ~/vsct-lab/docs/briefs/.
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "Times New Roman"
NAVY = RGBColor(0x1F, 0x38, 0x64)
GREEN = RGBColor(0x1E, 0x7B, 0x34)
ORANGE = RGBColor(0xB4, 0x53, 0x09)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x80, 0x80, 0x80)
HDR = "DEEAF6"
BORDER = "BFBFBF"


def run_fmt(r, size=11, bold=False, italic=False, color=None):
    r.font.name = FONT
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color is not None:
        r.font.color.rgb = color
    rPr = r._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(attr), FONT)


def add_p(doc, segs, size=11, style=None, align=None, space_after=5,
          space_before=0, line=1.12):
    p = doc.add_paragraph(style=style)
    if isinstance(segs, str):
        segs = [segs]
    for s in segs:
        if isinstance(s, str):
            txt, b, i, c = s, False, False, None
        else:
            txt = s[0]
            b = s[1] if len(s) > 1 else False
            i = s[2] if len(s) > 2 else False
            c = s[3] if len(s) > 3 else None
        r = p.add_run(txt)
        run_fmt(r, size=size, bold=b, italic=i, color=c)
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    return p


def heading(doc, text):
    return add_p(doc, [(text, True, False, NAVY)], size=12.5,
                 space_before=10, space_after=4, line=1.05)


def hr(doc, color="1F3864", sz=8):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)
    p.paragraph_format.space_after = Pt(6)
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_borders(table, color=BORDER, sz=4):
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(el)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        borders.append(e)
    anchor = None
    for tag in ("w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook"):
        found = tblPr.find(qn(tag))
        if found is not None:
            anchor = found
            break
    if anchor is not None:
        anchor.addprevious(borders)
    else:
        tblPr.append(borders)


def set_row_cantsplit(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def fill_cell(cell, segs, size=10, align=None, line=1.06):
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_after = Pt(2)
    pf.space_before = Pt(2)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    if isinstance(segs, str):
        segs = [segs]
    for s in segs:
        if isinstance(s, str):
            txt, b, i, c = s, False, False, None
        else:
            txt = s[0]
            b = s[1] if len(s) > 1 else False
            i = s[2] if len(s) > 2 else False
            c = s[3] if len(s) > 3 else None
        r = p.add_run(txt)
        run_fmt(r, size=size, bold=b, italic=i, color=c)


def make_table(doc, col_cm, rows, header=True, size=10):
    t = doc.add_table(rows=0, cols=len(col_cm))
    t.style = "Table Grid"
    t.autofit = False
    set_borders(t)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, cell in enumerate(cells):
            cell.width = Cm(col_cm[ci])
            if header and ri == 0:
                shade(cell, HDR)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            fill_cell(cell, row[ci], size=size)
        cur = t.rows[ri]
        set_row_cantsplit(cur)
        if header and ri == 0:
            repeat_header(cur)
    return t


def add_footer(doc):
    f = doc.sections[0].footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = f.add_run("VSCT progress brief · 19 October 2026 · page ")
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

    # Page setup: A4, EDF-style margins
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)

    # Normal style
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(11)
    st.paragraph_format.line_spacing = 1.12
    st.paragraph_format.space_after = Pt(5)
    try:
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    except Exception:
        pass

    # ---- Title block -------------------------------------------------
    add_p(doc, [("VSCT Thesis — Progress Brief", True, False, NAVY)],
          size=16, space_after=2, line=1.0)
    add_p(doc, [("Reducing False Negatives in Wazuh-Based Threat Detection: "
                 "A Volume-Adaptive Machine Learning Framework for Stealthy "
                 "Privilege Escalation Attacks", False, True, GRAY)],
          size=10.5, space_after=4, line=1.05)
    add_p(doc, [("Candidate: Zekarias Nigusu   ·   Supervisor: [name withheld]",
                 False, False, None)],
          size=11, space_after=1)
    add_p(doc, [("Prepared for the supervision meeting · 19 October 2026 · "
                 "project status as of 05:35 UTC", False, False, LGRAY)],
          size=9.5, space_after=2)
    hr(doc)

    # ---- 1. Status at a glance ----------------------------------------
    heading(doc, "1. Status at a glance")
    rows = [
        ["Pre-registration",
         "Approved and frozen v1.0 (18 Oct; SHA-256 b4dae188aefecbd4…). "
         "Any changes are recorded in the deviation log (§10) only."],
        ["Official collection",
         "Rows 1–10 of 45 verified (seven week-1 sessions, the two high-regime "
         "replacements, and the Windows row-8 repeat 2 — QC 1.56 eps OK, evidence "
         "verified; the first row-8 attempt missed the volume gate, excluded and "
         "repeated per protocol)."],
        ["Executions",
         "42 of ~165 scheduled attack executions complete and verified end-to-end "
         "in the archives — including the Windows row-8 repeat 2 (rc=0, markers "
         "verified, 05:23 UTC)."],
        ["Analysis pipeline",
         "Steps 1–5 built (parser → labels → features → conditions → paired "
         "statistics), independently cross-verified, byte-identical "
         "deterministic re-runs. Freeze pack prepared."],
        ["Next automatic batch",
         "Tonight (00:30 UTC): scheduled sessions 11–13 — the first "
         "high-volume T1078 session plus two Windows sessions."],
        ["Critical dates",
         "A5 corpus rebuild ~25 Oct · code freeze by ~26–28 Oct (before session "
         "#31) · test week (sessions 31–45) late Oct–early Nov · confirmatory "
         "results."],
    ]
    make_table(doc, [3.4, 12.1], rows)

    # ---- 2. Objectives -------------------------------------------------
    heading(doc, "2. Progress against the specific objectives")
    rows = [
        ["Objective", "Where we are (19 Oct 2026)", "Status"],
        ["General — volume-adaptive ML framework",
         "Framework and all evaluation conditions (C1–C5) built, "
         "pre-registered and dev-validated; confirmatory run gated on the "
         "frozen test week.",
         [("On track", True, False, GREEN)]],
        ["SO1 — replicate & characterize",
         "Global baseline implemented and independently reproduced. Sizing "
         "above target: 15 executions per technique×regime (target ≥ 12); "
         "~165 total (target ~100); > 60k labeled events already available "
         "from week-1 data. Characterization numbers come from the frozen "
         "runs.",
         [("Ahead of target", True, False, GREEN)]],
        ["SO2 — design, implement, integrate",
         "Features and VSCT implemented, documented, freeze-ready (Mondrian "
         "conformal thresholds, per-stratum calibration). Live Wazuh "
         "integration not yet built — decision requested today (§5).",
         [("Decision needed", True, False, ORANGE)]],
        ["SO3 — evaluate",
         "Evaluation and statistics machinery ready (paired exact McNemar, "
         "bootstrap CIs, matched aggregate 5% FP budget). One reconciliation "
         "note (execution-level / end-to-end secondaries) will be logged "
         "before the freeze; primary endpoint unchanged.",
         [("On track", True, False, GREEN)]],
        ["SO4 — feasibility & translate",
         "Acceptance targets fixed (latency p95, throughput, overhead). "
         "Measurement runs and the deployment guide are scheduled after the "
         "freeze (tied to §5).",
         [("Scheduled", True, False, GRAY)]],
    ]
    make_table(doc, [3.6, 9.1, 2.8], rows)
    add_p(doc, [("Assessment: the confirmatory core (SO1/SO3; RQ1–RQ2; "
                 "contributions 1–3) is fully instrumented and ahead of the "
                 "original plan; the only open structural items are the SO2 "
                 "integration decision (requested today) and the SO4 "
                 "feasibility package (scheduled post-freeze). Results are "
                 "gated by design on the pre-registered test week.",
                 False, True, None)],
          size=10, space_before=5, space_after=3)

    # ---- 3. Measurement integrity --------------------------------------
    heading(doc, "3. Measurement integrity highlights")
    bullets = [
        [("The false-negative premise is measured directly: ", True),
         "with the stock Wazuh ruleset (no custom rules), the attack sessions "
         "raise no elevated alerts — the malicious artifacts (auditd keys, "
         "UAC chain) appear only in the raw archives. Baseline snapshot "
         "(18 Oct): 12,007 alerts, 98.8% level 3; every attack-window alert "
         "is ambient level-3 noise."],
        [("Every official execution is marker-verified end-to-end ", True),
         "(e.g., 4 archive markers per T1548.003 execution; 32+ per T1078; "
         "the UAC chain confirmed for the Windows technique)."],
        [("Reliability discipline: ", True),
         "the first unattended night surfaced two silent instrumentation "
         "failures (Linux audit stream disabled by an unattended upgrade; "
         "Windows autologon cleared by servicing). Both were root-caused the "
         "same day, repaired, and permanently guarded (daily audit-guard job; "
         "auto-updates frozen; extended pre-run checks). Failed sessions were "
         "excluded and repeated per pre-registration §3 — no valid data "
         "affected."],
    ]
    for b in bullets:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    # ---- 4. Risks -------------------------------------------------------
    heading(doc, "4. Risks & mitigations")
    rows = [
        ["Risk", "Mitigation in place"],
        ["Windows endpoint reliability (automatic servicing can clear the "
         "interactive session)",
         "Autologon restored; Windows Update frozen; reboot + health check + "
         "mechanism repro passed; first replacement excluded on post-reboot churn "
         "→ repeat 2 passed once settled (QC 1.56 eps OK, evidence verified); "
         "pre-run guard being extended."],
        ["Silent telemetry failures",
         "Daily audit-guard job (00:15 UTC) plus an expected-rate sanity "
         "check in QC (high ≈ 136 eps — a half-rate session means a missing "
         "audit cascade)."],
        ["Freeze-window discipline (critical path)",
         "A5/A6 prep pack staged (run recipe, calibration checker, freeze "
         "manifest; checklist 4/6); freeze by ~26–28 Oct; no code changes "
         "after freeze."],
    ]
    make_table(doc, [5.6, 9.9], rows)

    # ---- 5. Decision ----------------------------------------------------
    heading(doc, "5. Decision requested today — live Wazuh integration (SO2)")
    add_p(doc, ["The thesis method (§3.7 / Table 1.1) integrates VSCT into the "
                "Wazuh pipeline: alert ingestion → scoring → calibrated "
                "decision → enriched write-back. Two completion paths — "
                "neither touches the frozen confirmatory analysis:"],
          size=10.5, space_after=4, line=1.1)
    add_p(doc, [("(a) Minimal live demonstration (recommended, ", True),
                ("if ~1 week of part-time effort is available after the "
                 "freeze): a small scoring service that consumes alerts and "
                 "writes back enriched alerts via the Wazuh API. Fully closes "
                 "SO2 and doubles as a defense demonstration.", False)],
          size=10.5, space_after=3, line=1.1)
    add_p(doc, [("(b) Documented descope: ", True),
                ("offline reference implementation plus an integration / "
                 "deployment guide (architecture, API contract, "
                 "configuration). Allowed by the thesis's own scope allowance; "
                 "recorded in the deviation table and limitations.", False)],
          size=10.5, space_after=3, line=1.1)
    add_p(doc, [("For awareness (no action required today): one statistical "
                 "reconciliation (execution-level + cluster-robust bootstrap; "
                 "end-to-end rule-stage FNR) will be logged as a pre-freeze "
                 "clarification/secondary — the primary endpoint is "
                 "unchanged.", False, True, None)],
          size=10, space_after=3, line=1.1)

    # ---- 6. Next steps ---------------------------------------------------
    heading(doc, "6. Next steps")
    for b in [
        [("Done this morning: ", True), "row 8 covered — repeat 2 passed (QC "
         "1.56 eps OK) and verified end-to-end (8/1/3 markers)."],
        [("Tonight: ", True), "sessions 11–13 (first high-volume T1078 + two "
         "Windows sessions — the same endpoint fix, now validated)."],
        [("20–26 Oct: ", True), "daily batches and verification; A5 corpus "
         "rebuild ~25 Oct; code freeze by ~26–28 Oct."],
        [("Late Oct–early Nov: ", True), "test week (sessions 31–45) → "
         "frozen confirmatory scoring → results."],
        [("November: ", True), "method chapter (outline ready), results "
         "chapter, deviation table; release and publication plan follow "
         "post-thesis."],
    ]:
        add_p(doc, b, style="List Bullet", size=10.5, space_after=3, line=1.1)

    add_p(doc, [("Prepared from the project repository on 19 October 2026. "
                 "Full objective-by-objective mapping: docs/thesis-alignment.md · "
                 "tracker: docs/remaining-work.md. All figures are reproducible "
                 "from the labels/ records and analysis reports.",
                 False, True, LGRAY)],
          size=8.5, space_before=8, space_after=0, line=1.05)

    add_footer(doc)

    doc.core_properties.title = "VSCT Thesis — Progress Brief (19 Oct 2026)"
    doc.core_properties.author = "Zekarias Nigusu"
    doc.save(out_path)
    print("saved:", out_path)


if __name__ == "__main__":
    base = os.path.expanduser("~/Downloads")
    build(os.path.join(base, "VSCT_Progress_Brief_2026-10-19.docx"))
    briefs = os.path.expanduser("~/vsct-lab/docs/briefs")
    os.makedirs(briefs, exist_ok=True)
    build(os.path.join(briefs, "2026-10-19-supervision-brief.docx"))
