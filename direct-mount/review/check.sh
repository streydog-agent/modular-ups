#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME="$scratch" XDG_CONFIG_HOME="$scratch" XDG_RUNTIME_DIR="$scratch" XDG_CACHE_HOME="$scratch" XDG_DATA_HOME="$scratch"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
for stage in board clearance fit gauge assembly cooling; do
    if [[ "$stage" == gauge ]]; then
        export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
    fi
    /usr/bin/python3 -B "$stage.py" "$@" > "$scratch/log" 2>&1 || { tail -c 1500 "$scratch/log"; exit 1; }
    grep -ao 'Verified .*HOLD\.' "$scratch/log"
done
