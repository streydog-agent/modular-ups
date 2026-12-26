#!/bin/bash
# Offline generation only. Run in a disposable clean checkout.
set -eu
cd "$(dirname "$0")"
py=/usr/bin/python3
if [ "${1:-check}" = check ]; then exec "$py" -B audit.py; fi
if [ "$1" != rebuild ]; then echo 'Use check or rebuild'; exit 2; fi
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME=$scratch XDG_CONFIG_HOME=$scratch XDG_RUNTIME_DIR=$scratch XDG_CACHE_HOME=$scratch XDG_DATA_HOME=$scratch TMPDIR=$scratch
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
check_command() {
    printf 'Running %s\n' "$*"
    "$@" > "$scratch/run.log" 2>&1 || { tail -c 1600 "$scratch/run.log"; exit 1; }
}
check_command "$py" -B design.py
check_command "$py" -B design.py --verify
check_command "$py" -B pack.py
check_command "$py" -B pockets.py
check_command "$py" -B exports.py "$scratch"
check_command "$py" -B audit.py --derive
check_command "$py" -B carrier.py
check_command "$py" -B rack.py "$scratch"
check_command blender --background --factory-startup -t 3 --python-exit-code 1 -P views.py -- "$scratch"
check_command "$py" -B sheets.py
cat KeyReopen.csv OverlayReopen.csv BaseReopen.csv
