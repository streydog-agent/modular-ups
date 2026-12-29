#!/bin/sh
# Read-only comparisons against the evidence in this checkout.
set -eu
cd "$(dirname "$0")"
case $# in
    0) mode=full ;;
    1) mode=$1 ;;
    *) mode=invalid ;;
esac
case "$mode" in
    quick) py=python3 ;;
    full) py=/usr/bin/python3 ;;
    *) echo "Usage: sh verification/verify.sh [quick|full]" >&2; exit 2 ;;
esac
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
"$py" -B -c 'if not __debug__: raise SystemExit("Run with Python assertions enabled")'
"$py" -B magnetics/check.py --check
"$py" -B fuses/check.py --check
echo 'Checking distributed station exports and adverse cases'
"$py" -B distributed/review/control.py
"$py" -B distributed/review/power.py
"$py" -B distributed/review/characterization.py
echo 'Replaying superseded auxiliary inputs for comparison'
"$py" -B domains/check.py --check
"$py" -B domains/challenges.py
echo 'Checking historical shared-rail design'
"$py" -B shared/check.py --check
if [ "$mode" = full ]; then
    "$py" -B clock-interface/check.py --check
    "$py" -B start/check.py --check --rtl
else
    "$py" -B clock-interface/check.py --host
    "$py" -B start/check.py --check
fi
"$py" -B ../electronics/distribution/SharedHead/windows.py --check
"$py" -B ../electronics/distribution/check.py
"$py" -B ../electronics/distribution/Assembly/build.py --check
"$py" -B ../tools/check_startup.py
if [ "$mode" = quick ]; then
    "$py" -B review/fit.py
    "$py" -B review/cooling.py
    exit 0
fi

bash thermal/check.sh
bash review/check.sh
