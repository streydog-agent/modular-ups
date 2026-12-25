#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 checks/roster.py
python3 modes/modes.py
python3 loss/loss.py
bash phases/reproduce.sh
python3 checks/storage.py
python3 checks/blocking.py
python3 checks/sampling.py
python3 checks/recovery.py
