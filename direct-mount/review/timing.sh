#!/bin/bash
# Replay the frozen regression, changing only the native board pair it sees.
set -euo pipefail
cd "$(dirname "$0")/../.."
root=$PWD
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HOME="$scratch" PYTHONDONTWRITEBYTECODE=1
for d in consolidation firmware engineering studies l32; do ln -s "$root/$d" "$scratch/$d"; done
mkdir "$scratch/direct-mount"
cp -r dual-phase/sync "$scratch/direct-mount/sync"
ln -s "$root/direct-mount/kicad" "$scratch/direct-mount/kicad"
python3 -B "$scratch/direct-mount/sync/check.py" --check
