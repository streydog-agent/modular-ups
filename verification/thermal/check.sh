#!/bin/bash
# Read-only by default. --write regenerates only the DP2 thermal tables.
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work" XDG_RUNTIME_DIR="$work" XDG_CACHE_HOME="$work"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part" /usr/bin/python3 -B contact.py "$@" > "$work/log" 2>&1 || { tail -c 1200 "$work/log"; exit 1; }
grep -aoE '(Interfaces|Passages|Gauges) .*HOLD' "$work/log"
for step in air sheets balance model remedy loads; do
    /usr/bin/python3 -B "$step.py" "$@"
done
