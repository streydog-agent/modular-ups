#!/bin/bash
# Regenerates local tables from checked-in geometry, logical populations and netlists.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
( cd electrical; python3 source/check_nets.py; python3 source/validate.py )
( cd mechanical; python3 source/verify.py )
( cd controls; python3 test_supervisor.py -v; python3 replay.py )
( cd dispatch; python3 test_dispatch.py -v; python3 study.py )
( cd analysis; python3 dynamics.py; python3 dividers.py )
python3 review/trace.py
python3 review/crosscheck.py
