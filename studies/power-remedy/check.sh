#!/bin/bash
# Scratch-only native regeneration and in-memory comparison of the numerical tables.
set -euo pipefail
cd "$(dirname "$0")"
here=$PWD
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME="$scratch/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export REMEDY_DIR="$scratch/studies/power-remedy"
mkdir -p "$HOME" "$REMEDY_DIR"
ln -s "$here/../../consolidation" "$scratch/consolidation"
/usr/bin/python3 -B variant.py --build
/usr/bin/python3 -B input_board.py --build
for b in Power Control; do
    cmp "$REMEDY_DIR/$b/$b.kicad_sch" "$b/$b.kicad_sch"
    cmp "$REMEDY_DIR/$b/$b.kicad_pro" "$b/$b.kicad_pro"
    cmp "$REMEDY_DIR/$b/fp-lib-table" "$b/fp-lib-table"
    cmp "$REMEDY_DIR/$b/sym-lib-table" "$b/sym-lib-table"
done
cmp "$REMEDY_DIR/Power/TabR2.pretty/"*.kicad_mod Power/TabR2.pretty/*.kicad_mod
/usr/bin/python3 -B audit.py --check --skip-cli
/usr/bin/python3 -B impedance.py --check
unset REMEDY_DIR
/usr/bin/python3 -B audit.py --check
PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part /usr/bin/python3 -B fit.py --check
for job in spectrum faults life edge budget; do
    python3 -B "$job.py" --check
done
