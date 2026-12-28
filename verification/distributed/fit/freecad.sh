#!/bin/sh
# Rebuild or reopen the native comparison file, independently of the KiCad projects.
set -eu
cd "$(dirname "$0")"
case "$*" in
    --check|--write) ;;
    *) echo 'Expected --check or --write' >&2; exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work" XDG_CONFIG_HOME="$work" XDG_RUNTIME_DIR="$work"
export XDG_CACHE_HOME="$work" XDG_DATA_HOME="$work" TMPDIR="$work"
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
if [ "$1" = --write ]; then
    /usr/bin/python3 -B cad.py --write
fi
/usr/bin/python3 -B cad.py --check
