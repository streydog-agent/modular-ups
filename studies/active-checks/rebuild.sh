#!/bin/bash
# Internal script. check.py calls this in an isolated writable copy only.
set -euxo pipefail
test -n "${ACTIVE_REBUILD:-}" && test "$PWD" = "$ACTIVE_REBUILD" && test ! -e .git || exit 2
export PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
python3 -B consolidation/check.py --native
python3 -B consolidation/boost/design.py
python3 -B consolidation/boost/footprint.py
/usr/bin/python3 -B consolidation/power/capture.py
/usr/bin/python3 -B consolidation/power/build.py
/usr/bin/python3 -B consolidation/limits/revision.py
python3 -B consolidation/limits/wiring.py
/usr/bin/python3 -B consolidation/tail/build.py
python3 -B consolidation/verify.py
python3 -B consolidation/system.py
/usr/bin/python3 -B consolidation/limits/input/copper.py
/usr/bin/python3 -B consolidation/limits/resistance.py
python3 -B consolidation/phase/screen.py
python3 -B consolidation/phase/verify.py --board
bash l32/clock/simulate.sh
python3 -B consolidation/timing.py
sh engineering/controls/test.sh
bash consolidation/head/run.sh
bash consolidation/mechanical/run.sh
(
 export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
 /usr/bin/python3 -B consolidation/tail/fit.py
 /usr/bin/python3 -B consolidation/kit.py
 /usr/bin/python3 -B consolidation/mechanical/kit_audit.py
 /usr/bin/python3 -B consolidation/mechanical/step_models.py
 /usr/bin/python3 -B consolidation/mechanical/check_step.py
)
bash consolidation/limits/fit/run.sh
python3 -B consolidation/check.py --native
