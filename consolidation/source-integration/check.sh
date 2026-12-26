#!/bin/sh
# Verify in a separate writable workspace. Includes the nonlinear window unless --quick.
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$work"' EXIT
export R1_OUT="$work" OPENBLAS_NUM_THREADS=1
for task in control power audit feeder current signals damping; do
    /usr/bin/python3 -B "$task.py"
done
if [ "${1:-}" != --quick ]; then /usr/bin/python3 -B window.py; fi
for artifact in "$R1_OUT"/*.csv; do
    cmp "$artifact" "$(basename "$artifact")"
done
for name in Power Control; do
    for model in "$name"/Shapes/*.step; do cmp "$model" "$R1_OUT/$model"; done
done
printf 'R1 native and numerical comparisons passed. HOLD.\n'
