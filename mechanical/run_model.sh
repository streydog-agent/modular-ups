#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p build/home freecad step
export HOME="$PWD/build/home" QT_QPA_PLATFORM=offscreen
export PYTHONPATH=/usr/lib/freecad/lib
/usr/bin/python3 -u build_model.py >build/last.log 2>&1
