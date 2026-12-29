#!/bin/bash
# Debian FreeCAD 1.0 + system Python 3. A disposable profile avoids dependence
# on local STEP import preferences, document backups or cached library choices.
set -euo pipefail
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export PYTHONUTF8=1 QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
case "${1:-verify}" in
    verify|joint)
        /usr/bin/python3 -Bu datums.py
        /usr/bin/python3 -Bu joinery.py ;;
    service)
        /usr/bin/python3 -Bu servicecheck.py ;;
    radius)
        /usr/bin/python3 -Bu radii.py ;;
    wires)
        /usr/bin/python3 -Bu wirecheck.py ;;
    harness)
        /usr/bin/python3 -Bu wired.py ;;
    access)
        /usr/bin/python3 -Bu access.py ;;
    controls)
        /usr/bin/python3 -Bu controlcheck.py ;;
    details)
        if [[ $# -eq 2 ]]; then
            /usr/bin/python3 -Bu details.py --views "$2"
        else
            /usr/bin/python3 -Bu details.py
        fi ;;
    mesh)
        /usr/bin/python3 -Bu views.py "${2:?Give the full path to a disposable mesh export}" ;;
    shop)
        /usr/bin/python3 -Bu procurement.py
        /usr/bin/python3 -Bu orders.py
        /usr/bin/python3 -Bu taps.py ;;
    support)
        /usr/bin/python3 -Bu supportcheck.py ;;
    retention)
        /usr/bin/python3 -Bu retention.py ;;
    frame)
        /usr/bin/python3 -Bu framecheck.py ;;
    exchange)
        /usr/bin/python3 -Bu joinery.py --write ;;
    replay)
        /usr/bin/python3 -Bu replay.py ;;
    station)
        /usr/bin/python3 -Bu assemblycheck.py ;;
    travel)
        /usr/bin/python3 -Bu motions.py ;;
    basis)
        /usr/bin/python3 -Bu basis.py ;;
    accounts)
        /usr/bin/python3 -Bu datums.py
        /usr/bin/python3 -Bu account.py ;;
    loading)
        /usr/bin/python3 -Bu loading.py ;;
    light)
        /usr/bin/python3 -Bu dispatch.py --check
        /usr/bin/python3 -Bu throat.py ;;
    publish-light)
        /usr/bin/python3 -Bu dispatch.py --write
        /usr/bin/python3 -Bu throat.py --write
        /usr/bin/python3 -Bu account.py --write ;;
    colours)
        /usr/bin/python3 -Bu pcbview.py Power Control ;;
    native)
        /usr/bin/python3 -Bu native.py
        /usr/bin/python3 -Bu reopen.py --write ;;
    reopen)
        /usr/bin/python3 -Bu reopen.py ;;
    *)
        echo 'Checks: replay, verify, joint, frame, wires, harness, access, controls, support, shop, details, retention, radius, service, station, travel, basis, accounts, loading, light or reopen. Write: mesh, exchange, publish-light, colours or native.'; exit 2;;
esac
