#!/bin/bash
# Run with Debian FreeCAD 1.0, KiCad 9 and optionally Blender 4.3.
set -eu
cd "$(dirname "$0")/tools"
mode=${1:-verify}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME=$tmp XDG_CONFIG_HOME=$tmp XDG_RUNTIME_DIR=$tmp XDG_CACHE_HOME=$tmp XDG_DATA_HOME=$tmp TMPDIR=$tmp
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
cad(){
    printf 'DP2  %s\n' "$*"
    /usr/bin/python3 -B "$@" > "$tmp/cad.log" 2>&1 || { tail -c 3000 "$tmp/cad.log"; return 1; }
    tail -c 400 "$tmp/cad.log"
}
case "$mode" in
    all|geometry) cad extract.py ;;
    verify|views|audit)
        cad extract.py "$tmp"
        for file in Components Drills Lands Outline FootZone; do cmp "../reports/$file.csv" "$tmp/$file.csv"; done ;;
    *) echo 'Use all, geometry, verify, views or audit.'; exit 2;;
esac
if [ "$mode" = geometry ] || [ "$mode" = all ]; then
    for pose in Source Packed Deployed; do cad assemble.py build "$tmp" "$pose"; done
    cad service.py build "$tmp"
    cad auxview.py build "$tmp"
    cad nest.py build "$tmp"
    cad evidence.py
    cad reservoir.py record
    cad inventory.py
fi
if [ "$mode" = verify ] || [ "$mode" = geometry ] || [ "$mode" = all ]; then
    readback=verify
    if [ "$mode" != verify ]; then readback=record; fi
    for pose in Source Packed Deployed; do cad assemble.py "$readback" "$tmp" "$pose"; done
    cad service.py "$readback" "$tmp"
    cad nest.py "$readback"
    cad auxview.py "$readback" "$tmp"
    cad auxcheck.py "$readback"
    cad startup.py "$readback" "$tmp"
    if [ "$mode" = verify ]; then cad reservoir.py verify; fi
    cad joint.py "$readback"
    cad headloom.py "$readback"
    cad station_fit.py "$readback"
    cad ../materials/review.py "$readback"
fi
if [ "$mode" = views ] || [ "$mode" = all ]; then
    if [ "$mode" = views ]; then
        for pose in Source Packed Deployed; do cad assemble.py mesh "$tmp" "$pose"; done
        cad service.py mesh "$tmp"
        cad auxview.py mesh "$tmp"
        cad nest.py mesh "$tmp"
        cad startup.py view "$tmp"
    fi
    for view in Startup Auxiliary Front Service Station Direct Mount Exploded Power Cooling Duct Nest Packed Deployed; do
        echo "DP2  $view"
        blender -b --factory-startup -t "${DP_THREADS:-2}" --python-exit-code 1 -P render.py -- "$tmp" "$view" >"$tmp/render.log" 2>&1 || { tail -c 1000 "$tmp/render.log"; exit 1; }
    done
fi
cad audit.py
