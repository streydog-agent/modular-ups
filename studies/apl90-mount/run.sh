#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
export QT_QPA_PLATFORM=offscreen
/usr/bin/python3 -B study.py
/usr/bin/python3 -B form.py
/usr/bin/python3 -B mount.py
