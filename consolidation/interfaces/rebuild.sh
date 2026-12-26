#!/bin/sh
set -e
cd "$(dirname "$0")"
export HOME="$(mktemp -d)"
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
export QT_QPA_PLATFORM=offscreen
/usr/bin/python3 -B carrier.py lib
/usr/bin/python3 -B mount.py package
/usr/bin/python3 -B capture.py
/usr/bin/python3 -B carrier.py
/usr/bin/python3 -B mount.py
/usr/bin/python3 -B integrate.py
/usr/bin/python3 -B ../../studies/head-choice/compare.py
/usr/bin/python3 -B ../../studies/shutdown/check.py
/usr/bin/python3 -B ../../studies/safety-rails/rails.py
/usr/bin/python3 -B ../../studies/inverter-interface/screen.py
/usr/bin/python3 -B fit.py
/usr/bin/python3 -B ../../studies/shutdown/faults.py
/usr/bin/python3 -B ../../studies/safety-rails/couple.py
/usr/bin/python3 -B draw.py
/usr/bin/python3 -B witness.py
