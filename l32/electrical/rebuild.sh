#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p fixtures verification libraries
python3 source/capture.py
python3 source/capture.py --instrument
python3 source/capture.py --upgrade
python3 source/interfaces.py
python3 source/contracts.py
for spec in kicad/Battery_L32 instrument/Instrument_L32 upgrade/Upgrade_L32; do
    name=${spec#*/}
    sch="$spec.kicad_sch"
    kicad-cli sch erc --exit-code-violations --severity-all -o "verification/kicad_$name.rpt" "$sch"
    kicad-cli sch export pdf --no-background-color -o "$name.pdf" "$sch"
    kicad-cli sch export netlist --format kicadxml -o "verification/net_$name.xml" "$sch"
    kicad-cli sch export bom --fields 'Reference,Value,Status,${QUANTITY},${DNP}' --labels 'Ref,Value,Status,Count,DNP' -o "$name-review.csv" "$sch"
done
python3 source/check_nets.py
python3 source/validate.py
