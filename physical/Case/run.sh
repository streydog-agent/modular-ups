#!/bin/bash
# Cold geometry only. Debian FreeCAD 1.0 and the system Python.
set -euo pipefail
if [[ $# -gt 1 ]]
then
    destination=$(realpath -m "$2")
fi
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export QT_QPA_PLATFORM=offscreen PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:.
action=${1:-gauge}
case_meshes() {
    /usr/bin/python3 -Bu facets.py "$1"
    /usr/bin/python3 -Bu composition.py "$1"
}
case_render() {
    blender -b --factory-startup -t 2 --python-exit-code 2 --python studio.py -- "$profile" "$1" "$2" "$3" "$destination/$1.png"
}
case "$action" in
    sources|loom|breakout|holder|bead|clamp|operate|sequence|forces|reach|cuts|strain|supportfit|gauge|nests|transit|pan|seating|handwell|locks|motion|deflect|mass|limits|registration|balance|parking|tapes|fieldkit|profiles|bearings|access|inventory) /usr/bin/python3 -Bu "$action.py" ;;
    underside) /usr/bin/python3 -Bu transit.py --lower ;;
    softbase) /usr/bin/python3 -Bu balance.py --local ;;
    drawings)
        /usr/bin/python3 -Bu sections.py "$profile/sections.json"
        /usr/bin/python3 -Bu drawings.py "$profile/sections.json" "$profile/Case.pdf"
        if [[ $# -gt 1 ]]
        then
            cp -- "$profile/Case.pdf" "$destination"
        else
            cmp -- "$profile/Case.pdf" Case.pdf
        fi ;;
    package) /usr/bin/python3 -Bu package.py check ;;
    export)
        : "${destination:?Supply an output directory}"
        /usr/bin/python3 -Bu package.py build "$destination"
        /usr/bin/python3 -Bu package.py verify "$destination" ;;
    meshes)
        case_meshes "${destination:?Supply an output directory}" ;;
    preview|views)
        mkdir -p "${destination:?Supply an output directory}"
        case_meshes "$profile"
        if [[ $action == preview ]]
        then
            case_render Split 1600 24
        else
            case_render Split 2260 16
            case_render Deployed 1900 16
            case_render Packed 1720 14
            case_render Closed 1650 14
        fi ;;
    *) echo "See physical/Case/README.md for checks and export commands."; exit 2 ;;
esac
