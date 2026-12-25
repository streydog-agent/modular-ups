# L3.01 technical design review

**Decision — HOLD architecture freeze.** Retain the expandable source chain and interchangeable inverter as the candidates for the next iteration. Proceed with corrected CAD, engineering calculations, simulation, inert mock-ups and process planning. Keep purchasing, board transfer, fabrication, energized tests, operation and ratings on hold.

Open the [18-page decision report](L3_TDR.pdf) first. Pages 1–6 give the decision and supporting calculations. Pages 7–15 contain the nine paired reviews. Pages 16–18 assign the work. Use a working copy of the [Excel register](L3_register.xlsx) to track the 15 open actions. Select the links on **Start**. The blue cells on **Actions** record state, evidence and independent signoff.

## Correction to the earlier L3 fit study

The small kit's case still measures 314 × 282 × 224 mm in CAD, an external volume of **19.834752 L**. Withdraw the earlier conclusion that the internal packing clears. The original interference test compared separate objects and missed a self-intersection repeated on all three positive cables. At the 6.5 mm trial jacket diameter, CON2 measured 2.60 mm interference at one sample. The chair's FreeCAD check found 2.853 mm at the closest points between the same sections.

A [separate routing experiment](decisions/Coil_option.csv) reversed the rise of the red coil. The minimum checked gap became 0.749 mm. This has yet to be validated with real cable, guards, bends, deployed reach or divider tolerances. The original CAD and KiCad designs remain unchanged. The ID K01 risk in the frozen brief was P1. This newly confirmed interference makes packing a P0 issue under A02.

## Basis and decision rules

The reviewed design snapshot is **2607cd4**. The [pre-read](brief/Readme.md) and [file digests](brief.sha256) preserve the common information distributed before the reviews. The decision report and actions take precedence over conflicting claims in that pre-read and the earlier illustrated design study. Keep the inherited electrical holds until explicitly resolved.

The [panel](brief/Panel.csv) comprised two AI subagents with different engineering perspectives per discipline. Each received a [common procedure](brief/Instructions.md) requiring separate review of the pre-read and source evidence. The [18 original returns](reviews/) are preserved. AI reviewers can share blind spots and cannot approve safety or certify equipment. Each was asked for two findings. Counts measure submitted observations, including overlap. They do not estimate defect rates or rank disciplines.

**15 HOLD, 3 CONDITIONAL, 0 PROCEED.** PWR1 and PWR2 supported limited simulation and MFG1 supported process studies. The chair mapped [all 36 findings](decisions/Findings.csv) to A01–A14 and added A15 for inherited safety obligations. All 13 P0 actions block their named commitments. The two P1 actions must close before their respective claims or releases. No hardware was tested.

## Evidence index

| Review material | Contents |
|---|---|
| [Requirements](brief/Requirements.csv) and [changes](brief/Changes.csv) | 16 requirements and 11 changes or assumptions. Cold service, 120 V, dry separation, accessory lockout and separate transport of the larger inverter need explicit disposition. |
| [Functional electrical architecture](brief/Architecture.pdf) | Proposed paths with an [editable source](brief/Architecture.dot) and [SVG](brief/Architecture.svg). Original [KiCad projects](../electrical/) remain at D.01. |
| [Critical BOM](brief/BOM.csv), [reference list](brief/Reference_BOM.csv) and [geometry](brief/Envelope.csv) | 32 candidates and allocations, 449 schematic references before omissions, and 1,821 CAD feature rows. A reservation does not establish fit or a purchasable part. |
| [Thermal screen](brief/Heat.csv), [contact heat](brief/Joint.csv) and [energy](brief/Energy.csv) | Sensitivities. See the [chair checks](decisions/Checks.csv) and [91 orders](decisions/Order_check.csv) for additional bounds. |
| [FMEA](brief/FMEA.csv), [risks](brief/Risks.csv) and [verification plan](brief/Verification.csv) | 18 failure scenarios, 12 risks, 38 Rev D tests and 6 additional checks. All verification rows remain open. |
| [Decisions](decisions/Votes.csv) and [actions](decisions/Actions.csv) | Votes, counterarguments, traceable owners, evidence required and remaining gates. |
| [CAD evidence](../chain/README.md) and [digital checks](decisions/digital_checks.txt) | Baseline models, numerical and schematic audits. Additional [cable](decisions/Self_clearance.csv) and [offset](decisions/Approach_offset.csv) checks challenge nominal fit. |

## Reproduce the review

Use a scratch copy to avoid overwriting action status or evidence. The validation command reads the distributed files. It requires Python 3, PyMuPDF and openpyxl. It compares the report and workbook to the primary records and replays every order and omission against the original dispatch solver.

```bash
cd tdr
sha256sum -c brief.sha256
python3 scripts/validate.py
```

For the digital checks below, start in the top-level project directory. The scripts expect KiCad CLI 9, FreeCAD 1.0 Python modules, Python 3, XlsxWriter, ReportLab, ImageMagick, Open Sans and DejaVu Sans Mono. Paths reflect the Linux review environment. The baseline check operates on copies under the ignored build directory. The coil experiment writes a temporary Python module there. The collection and action scripts reconstruct the original open state.

```bash
bash tdr/scripts/recheck.sh
cd tdr
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B scripts/selfcheck.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B scripts/coil_option.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B scripts/offset.py
python3 scripts/collect.py
python3 scripts/actions.py
python3 scripts/challenge.py
python3 scripts/book.py
python3 scripts/report.py
python3 scripts/validate.py
```

The leading zeroes in issue identifiers are significant. Open the workbook for formatted data. Use the CSV files as text for comparisons. The reviewed baseline is [Rev D](../references/Battery_Module_Design_RevD.md). The [legacy issue register](../verification/issues.csv) still applies.
