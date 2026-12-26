#!/bin/bash
# Rebuild only the isolated review studies. No production plots or target programming.
set -euo pipefail
cd "$(dirname "$0")"
scratch="$(mktemp -d)"
export HOME="$scratch" XDG_CACHE_HOME="$scratch" XDG_DATA_HOME="$scratch" XDG_CONFIG_HOME="$scratch"
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part QT_QPA_PLATFORM=offscreen
/usr/bin/python3 -B shapes.py
/usr/bin/python3 -B layout.py
/usr/bin/python3 -B field.py
/usr/bin/python3 -B verify.py
/usr/bin/python3 -B returns.py
/usr/bin/python3 -B ../../studies/controller-architecture/audit.py
kicad-cli sch export pdf --exclude-pdf-metadata -o Supervisor.pdf Supervisor.kicad_sch
kicad-cli pcb export step --force --no-dnp --user-origin 100x50mm -o Supervisor.step Supervisor.kicad_pcb
/usr/bin/python3 -B drawing.py
/usr/bin/python3 -B fit.py
