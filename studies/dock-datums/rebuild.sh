#!/bin/bash
set -eu
cd "$(dirname "$0")"
scratch="$(mktemp -d)"
export HOME="$scratch" XDG_CONFIG_HOME="$scratch" XDG_RUNTIME_DIR="$scratch"
export XDG_CACHE_HOME="$scratch" XDG_DATA_HOME="$scratch" TMPDIR="$scratch"
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
for name in source controller; do
    for stage in parts assembly checks prints; do
        /usr/bin/python3 -B build.py "$name" "$stage"
    done
done
for program in mates.py service.py outputs.py stacks.py audit.py; do
    /usr/bin/python3 -B "$program"
done
