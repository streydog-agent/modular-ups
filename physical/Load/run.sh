#!/bin/bash
# Debian FreeCAD 1.0. Isolate display configuration and serializer defaults.
set -euo pipefail
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export PYTHONUTF8=1 QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
case "${1:-check}" in
    colour) /usr/bin/python3 -Bu assembly.py --colour ;;
    native)
        /usr/bin/python3 -Bu assembly.py
        /usr/bin/python3 -Bu reopen.py --write ;;
    verify) /usr/bin/python3 -Bu reopen.py --exchange ;;
    update) /usr/bin/python3 -Bu load_exchange.py --write ;;
    check)
        /usr/bin/python3 -Bu load_exchange.py --check
        /usr/bin/python3 -Bu load_exchange.py --posed ;;
    geometry) /usr/bin/python3 -Bu load_exchange.py --geometry ;;
    travel)
        /usr/bin/python3 -Bu motion.py
        /usr/bin/python3 -Bu release_fit.py ;;
    service)
        /usr/bin/python3 -Bu seat.py
        /usr/bin/python3 -Bu operation.py
        /usr/bin/python3 -Bu receipt.py
        /usr/bin/python3 -Bu control.py --fit
        /usr/bin/python3 -Bu earth.py ;;
    shop)
        /usr/bin/python3 -Bu production.py
        python3 -Bu flats.py
        python3 -Bu bill.py
        /usr/bin/python3 -Bu project.py ;;
    handling)
        /usr/bin/python3 -Bu handling.py
        /usr/bin/python3 -Bu tighten.py
        /usr/bin/python3 -Bu sole.py ;;
    details)
        /usr/bin/python3 -Bu project.py --json "$profile/tiles.json"
        /usr/bin/python3 -Bu machined.py "$profile/tiles.json"
        /usr/bin/python3 -Bu plates.py
        /usr/bin/python3 -Bu gauge.py ;;
    views)
        /usr/bin/python3 -Bu photo.py "$profile"
        OMP_NUM_THREADS=2 blender -b --factory-startup -t 2 --python-exit-code 2 \
            --python render.py -- "$profile" "${@:2}"
        mkdir -p Views
        for picture in "$profile"/*.png; do
            base=$(basename "$picture" .png)
            convert "$picture" -strip -sampling-factor 4:4:4 -quality 91 "Views/$base.jpg"
        done ;;
    guide) /usr/bin/python3 -Bu guide.py ;;
    *) echo 'Select colour, native, verify, update, check, geometry, travel, service, shop, handling, details, views or guide' >&2; exit 2 ;;
esac
