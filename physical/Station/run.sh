#!/bin/bash
# Debian FreeCAD 1.0 + system Python 3. A disposable profile avoids dependence
# on local STEP import preferences, document backups or cached library choices.
set -euo pipefail
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
case "${1:-verify}" in
    verify|joint)
        /usr/bin/python3 -B datums.py
        /usr/bin/python3 -B joinery.py ;;
    service)
        /usr/bin/python3 -B servicecheck.py ;;
    radius)
        /usr/bin/python3 -B radii.py ;;
    wires)
        /usr/bin/python3 -B wirecheck.py ;;
    frame)
        /usr/bin/python3 -B framecheck.py ;;
    exchange)
        /usr/bin/python3 -B joinery.py --write ;;
    *)
        echo 'Use verify, joint, frame, wires, radius, service or exchange.'; exit 2;;
esac
