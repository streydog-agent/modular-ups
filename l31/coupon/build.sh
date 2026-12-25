#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1 HOME="$PWD/build/home" PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part QT_QPA_PLATFORM=offscreen
mkdir -p "$HOME"
/usr/bin/python3 -B -u build.py "$@" >build/log.txt 2>&1 || { tail -18 build/log.txt; exit 1; }
grep -E 'hits|reopened' build/log.txt
