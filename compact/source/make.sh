#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models build review
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part QT_QPA_PLATFORM=offscreen
for name in "${@:-Packed}"; do
    export HOME="$PWD/build/home-$name"
    mkdir -p "$HOME"
    /usr/bin/python3 -u source/make.py "$name" > "build/$name.log" 2>&1 || { tail -16 "build/$name.log"; exit 1; }
    tail -4 "build/$name.log"
done
