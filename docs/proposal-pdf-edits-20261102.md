# Proposal PDF edits — 2026-11-02

**File edited:** `~/Desktop/Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`
(27 pages, A4). An identical copy at
`~/edf_thesis_proposal/Reducing_False_Negatives_in_Wazuh-Based_Threat_DetectionN.pdf`
was updated too.

**Backups:**
- `…Desktop/…DetectionN.pdf.bak-before-20261102`
- `…edf_thesis_proposal/…DetectionN.pdf.bak-before-20261102`

**Method:** PyMuPDF redaction of the old text (removed, not covered), then
replacement text inserted in Liberation Serif (metric-compatible with Times New
Roman). Page count, A4 size, title, subject, author and Word metadata preserved.

## Page map (PDF page / printed page)

| PDF page | Printed page | Section | Change |
|---:|---:|---|---|
| 10 | 4 | §1.3.2 Specific objectives | "at least **12** executions" → "at least **15** executions" |
| 10 | 4 | Table 1.1 | "**≥12** labelled executions" → "**≥15** labelled executions" |
| 12 | 6 | §1.5 Expected Outcome, bullet 3 | Reworded to add "**15-session test week**" while keeping the ≥50% target |
| 12 | 6 | §1.6 Delimitation, final paragraph | Temporal/behavioural features changed from "secondary, optional component" to "**integrated into condition C2**"; XGBoost C4 vs C1 remains optional/exploratory |
| 17 | 11 | Table 3.1 | C2 feature set "Static snapshot" → "**Static + temporal**" |
| 18 | 12 | §3.4.1 Sampling | 15 → **at least 15** per technique/regime (**25** low-volume); 27 → **33** sessions; 135 → **165** executions; "three sessions" → "**three to five sessions**"; test week **5 medium/high + 15 low** per cell; 15 → **45** low-volume executions |
| 19 | 13 | §3.5 Feature Engineering | "supports the primary conditions (C1–C2)" → "**supports C1; C2 adds temporal/behavioural features**" |
| 19 | 13 | §3.5 Temporal feature paragraph | "(optional)" → "**(integrated in C2)**" |

## Checked but unchanged

- **Page 22, §3.8:** "a ≥50% relative reduction is the pre-specified practical
  target" is the success criterion and was deliberately left unchanged.

## Consistency note

The revised design is: low-volume cells have **5 sessions × 5 executions = 25**
total (3 test-week sessions), medium/high cells have **3 sessions × 5 = 15**
total (1 test-week session). Totals: **33 sessions, 165 executions**. The test
week is **15 sessions × 5 = 75 executions** (9 low-volume + 6 medium/high),
giving **45 low-volume executions** (3 techniques × 15).
