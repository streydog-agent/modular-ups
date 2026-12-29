#!/bin/bash
# Cold geometry only. Debian FreeCAD 1.0 and the system Python.
set -euo pipefail
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export QT_QPA_PLATFORM=offscreen PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:.
action=${1:-gauge}
case "$action" in
    sources|loom|breakout|holder|bead|clamp|operate|sequence|forces|reach|cuts|strain|supportfit|gauge|nests|transit|pan|seating|handwell|locks|motion|deflect|mass|limits|registration|balance|parking|tapes|fieldkit|profiles|bearings) /usr/bin/python3 -Bu "$action.py" ;;
    underside) /usr/bin/python3 -Bu transit.py --lower ;;
    softbase) /usr/bin/python3 -Bu balance.py --local ;;
    drawings)
        /usr/bin/python3 -Bu sections.py "$profile/sections.json"
        /usr/bin/python3 -Bu drawings.py "$profile/sections.json" "$profile/Case.pdf"
        if [[ $# -gt 1 ]]
        then
            cp -- "$profile/Case.pdf" "$2"
        else
            cmp -- "$profile/Case.pdf" Case.pdf
        fi ;;
    preview)
        dest=$(realpath -m "${2:?Supply an output directory}")
        /usr/bin/python3 -Bu facets.py "$profile"
        /usr/bin/python3 -Bu composition.py "$profile"
        mkdir -p "$dest"
        blender -b --factory-startup -t 2 --python-exit-code 2 --python studio.py -- "$profile" Split 1600 24 "$dest/Split.png" ;;
    *) echo "Checks: sources, loom, breakout, holder, bead, clamp, operate, sequence, forces, reach, cuts, strain, supportfit, gauge, nests, transit, pan, seating, handwell, locks, motion, deflect, mass, limits, registration, balance, parking, tapes, fieldkit, bearings, underside, softbase, profiles, drawings [output.pdf]. Images: preview output-folder."; exit 2 ;;
esac
