#!/bin/bash
set -eu
cd "$(dirname "$0")"
export HOME="$PWD/build/home"
for v in chain dock interior; do
  blender -b --factory-startup -t 3 --python-exit-code 1 -P draw_model.py -- "$v" > "build/render-$v.log" 2>&1
done
