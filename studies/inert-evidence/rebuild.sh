#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
py=/usr/bin/python3
if [ "${1:-check}" = check ]; then exec "$py" -B plan.py; fi
if [ "$1" != rebuild ]; then echo 'Use check or rebuild'; exit 2; fi
"$py" -B plan.py --derive
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME=$scratch XDG_CONFIG_HOME=$scratch XDG_RUNTIME_DIR=$scratch XDG_CACHE_HOME=$scratch XDG_DATA_HOME=$scratch TMPDIR=$scratch
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
"$py" -B fixture.py > "$scratch/cad.log" 2>&1 || { tail -c 1200 "$scratch/cad.log"; exit 1; }
"$py" -B draw.py
# Native CAD timestamps can differ. Compare geometries and blank records instead.
cat Reopen.csv
