#!/bin/sh
# Offline comparisons only. Run from any working directory.
set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
python3 -B studies/controls-integration/check.py --check
python3 -B firmware/kit/build.py --emulate
"${KICAD_PYTHON:-/usr/bin/python3}" -B firmware/kit/topology.py
python3 -B firmware/kit/records.py
python3 -B studies/clock-validation/check.py --check
printf '%s\n' 'Offline comparisons complete. No physical device checked. HOLD'
