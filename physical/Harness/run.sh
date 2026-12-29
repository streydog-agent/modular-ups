#!/bin/bash
# Debian FreeCAD 1.0. Keep OCCT settings and GUI state out of the user profile.
set -euo pipefail
cd "$(dirname "$0")"
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
export HOME="$profile" XDG_RUNTIME_DIR="$profile" XDG_CONFIG_HOME="$profile"
export XDG_DATA_HOME="$profile" XDG_CACHE_HOME="$profile" TMPDIR="$profile"
export PYTHONUTF8=1 QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:$PWD/../Station:/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
execpath=/usr/bin/python3
"$execpath" -Bu "$@"
