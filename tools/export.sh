#!/bin/bash
# Regenerates the two review schematics and audit artifacts. Run on a working copy.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 tools/capture.py
python3 tools/capture.py --instrument
python3 tools/interfaces.py
python3 electrical/fixtures/draw_harness.py
for variant in Battery_D Instrument_D; do
    dir=kicad
    if [[ $variant == Instrument_D ]]; then dir=instrument; fi
    sch="electrical/$dir/$variant.kicad_sch"
    kicad-cli sch erc --exit-code-violations --severity-all -o "verification/kicad_$variant.rpt" "$sch"
    kicad-cli sch export pdf --no-background-color -o "documentation/$variant.pdf" "$sch"
    kicad-cli sch export netlist --format kicadxml -o "verification/net_$variant.xml" "$sch"
    kicad-cli sch export bom --fields 'Reference,Value,Status,${QUANTITY},${DNP}' --labels 'Ref,Value,Status,Count,DNP' -o "electrical/$variant-review.csv" "$sch"
done
python3 tools/check_nets.py
python3 tools/contracts.py

