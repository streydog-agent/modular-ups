#!/bin/bash
# Run from Battery_Module_RevD. Retain source files intact.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
mkdir -p tdr/build/check tdr/decisions
out="$PWD/tdr/decisions"
cp -r analysis electrical tools verification tdr/build/check/
mkdir -p tdr/build/check/chain
cp -r chain/source chain/review chain/models tdr/build/check/chain/
cd tdr/build/check
{
kicad-cli version
for variant in Battery_D Instrument_D; do
    dir=kicad
    if [[ $variant == Instrument_D ]]; then dir=instrument; fi
    sch="electrical/$dir/$variant.kicad_sch"
    kicad-cli sch erc --exit-code-violations --severity-all -o "verification/kicad_$variant.rpt" "$sch"
    tail -2 "verification/kicad_$variant.rpt"
    kicad-cli sch export netlist --format kicadxml -o "verification/net_$variant.xml" "$sch"
done
python3 tools/check_nets.py
python3 analysis/test_model.py -v
python3 verification/inhibit.py
python3 chain/source/budget.py
python3 chain/source/verify.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B chain/source/approach.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B chain/source/interface.py
echo 'All listed digital checks completed. No hardware test was run.'
} > "$out/digital_checks.txt" 2>&1
