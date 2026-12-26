#!/bin/bash
# Offline-only K01 review. Run from any directory.
set -eu
cd "$(dirname "$0")/.."
mode=${1:-audit}
python=/usr/bin/python3
export PYTHONDONTWRITEBYTECODE=1
case "$mode" in
  audit) exec "$python" -B compact-kit/audit.py ;;
  verify|geometry|all|views|redline) ;;
  *) printf '%s\n' 'Use audit, verify, geometry, all, views or redline.' >&2
     exit 2 ;;
esac
"$python" -B compact-kit/audit.py --inputs
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME=$scratch XDG_CONFIG_HOME=$scratch XDG_RUNTIME_DIR=$scratch XDG_CACHE_HOME=$scratch XDG_DATA_HOME=$scratch TMPDIR=$scratch
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
export PYTHONPATH="/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:$PWD/l32/mechanical/source"
cad() {
    printf '\nBuilding %s\n' "$*"
    "$python" -B "$@" > "$scratch/cad.log" 2>&1 || { tail -n 40 "$scratch/cad.log"; return 1; }
    tail -n 3 "$scratch/cad.log"
}
if [ "$mode" = geometry ] || [ "$mode" = all ]; then
    cad compact-kit/pads.py
    for pose in Packed Deployed; do
        cad compact-kit/build.py "$pose" checks
        cad compact-kit/build.py "$pose" export
    done
fi
if [ "$mode" != views ] && [ "$mode" != redline ]; then
    for pose in Packed Deployed; do cad compact-kit/build.py "$pose" verify; done
fi
if [ "$mode" = geometry ] || [ "$mode" = all ]; then
    cad manufacturing/kit-hardware/make.py
    cad manufacturing/kit-hardware/prints_k.py
    cad manufacturing/mechanical/bom.py
    cad compact-kit/roles.py
    for script in lift packing interleave probe guard overlay expansion clearance check jaws; do
        cad "studies/kit-tolerances/$script.py"
    done
fi
if [ "$mode" != verify ] && [ "$mode" != views ]; then
    cad studies/kit-tolerances/redline.py
fi
if [ "$mode" = views ] || [ "$mode" = all ]; then
    for pose in Packed Deployed; do cad compact-kit/build.py "$pose" mesh "$scratch"; done
    for job in Case Open Lower Layers Row Deployed Station Control Tail; do
        printf 'Rendering %s\n' "$job"
        blender --background --factory-startup -t "${K01_THREADS:-2}" --python-exit-code 1 -P compact-kit/render.py -- "$scratch" "$job" > "$scratch/render.log" 2>&1 || {
            tail -n 40 "$scratch/render.log"; exit 1;
        }
    done
fi
if [ "$mode" != verify ] && [ "$mode" != redline ]; then cad compact-kit/guide.py; fi
"$python" -B compact-kit/audit.py
