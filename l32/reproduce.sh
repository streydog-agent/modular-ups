#!/usr/bin/env bash
# Offline L3.2. Run in a writable copy. Installs nothing.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
if [[ " $* " == *" --kicad "* ]]; then bash electrical/rebuild.sh; fi
if [[ " $* " == *" --cad "* ]]; then
    (cd mechanical
     bash source/make.sh Packed Deployed Upgrade Expansion
     PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B source/packing_check.py
     python3 source/viewer.py
     bash source/render.sh Source Branch Dock Row Lower Layers)
fi
python3 clock/timing.py
python3 clock/check_mapping.py
bash clock/simulate.sh
python3 dispatch/evaluate.py
python3 thermal/thermal.py
python3 thermal/ripple.py
bash protection/reproduce.sh
python3 checks/combined.py
python3 checks/skew.py
python3 checks/range.py
python3 checks/stability.py
python3 checks/audit.py | tee checks/Audit.txt
if [[ " $* " == *" --report "* ]]; then python3 review/report.py; fi
