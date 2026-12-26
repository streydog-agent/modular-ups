#!/bin/bash
# Read only. KiCad 9, FreeCAD 1.0 and Debian Python with NumPy/SciPy.
set -eu
cd "$(dirname "$0")"
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp" XDG_RUNTIME_DIR="$temp" XDG_CACHE_HOME="$temp"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
/usr/bin/python3 -B pins.py
/usr/bin/python3 -B sheets.py
/usr/bin/python3 -B balance.py
PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part" /usr/bin/python3 -B contacts.py > "$temp/log" 2>&1 || { tail -c 800 "$temp/log"; exit 1; }
grep -ao 'Verified .*HOLD\.' "$temp/log"
