#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/home-render review
export HOME="$PWD/build/home-render"
for v in "$@"; do
    blender -b --factory-startup -t 2 --python-exit-code 1 -P source/render.py -- "$v" ${DRAFT:-} > "build/render-$v.log" 2>&1 || { tail -12 "build/render-$v.log";exit 1; }
done
