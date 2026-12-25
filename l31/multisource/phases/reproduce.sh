#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
for file in phases beats tracking unlock verify
do
    python3 -B "$file.py"
done
