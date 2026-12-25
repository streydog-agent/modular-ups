#!/usr/bin/env bash
# Regenerate in a disposable clean copy. This script never writes to the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HOME="$work/home"
mkdir -p "$HOME" "$work/tree"
root=$PWD
cp -r boards engineering l32 studies "$work/tree/"
cd "$work/tree"
sh engineering/controls/test.sh
python3 engineering/controls/interlocks.py
python3 engineering/controls/profiles.py
bash l32/reproduce.sh --kicad
python3 studies/L33_Feasibility/screen.py
python3 engineering/analysis/budget.py
python3 engineering/analysis/sweep.py
python3 engineering/analysis/protection.py
python3 engineering/analysis/line.py
(cd boards/clock && /usr/bin/python3 board.py && /usr/bin/python3 verify.py && /usr/bin/python3 screen.py)
(cd boards/guard && /usr/bin/python3 build.py && /usr/bin/python3 build.py --interlock && /usr/bin/python3 verify.py)
(cd boards/power && /usr/bin/python3 generate.py && /usr/bin/python3 verify.py)
/usr/bin/python3 boards/review/extract.py
python3 engineering/native.py
python3 boards/review/atlas.py
if [[ "${1:-}" == "--fit" ]]; then
    PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B boards/review/fit.py
    blender -b --factory-startup -t 2 --python-exit-code 1 -P boards/review/render.py
fi
for dir in l32 engineering/analysis boards/review studies/L33_Feasibility; do
    while read -r p;do cmp "$root/$p" "$p";done < <(find "$dir" -type f -name '*.csv' | sort)
done
cmp "$root/engineering/analysis/Protection.json" engineering/analysis/Protection.json
cmp "$root/boards/clock/edges.csv" boards/clock/edges.csv
echo 'PASS cold rebuild and CSV comparisons'
