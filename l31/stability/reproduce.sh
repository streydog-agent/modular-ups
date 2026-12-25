#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="${MPLCONFIGDIR:-${TMPDIR:-/tmp}/l31-matplotlib}"
for file in control/inner control/input_port control/sampled control/resonance control/periodic port/port switching/switching verify report
do
    echo "Running $file.py"
    python3 "$file.py"
done
