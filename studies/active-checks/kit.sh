#!/bin/bash
# Successor chain in a separate clean copy.
set -euxo pipefail
test -n "${ACTIVE_REBUILD:-}" && test "$PWD" = "$ACTIVE_REBUILD" && test ! -e .git || exit 2
export PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
python3 -B manufacturing/pcba/verify.py
/usr/bin/python3 -B manufacturing/pcba/verify.py --native
/usr/bin/python3 -B consolidation/interfaces/witness.py
/usr/bin/python3 -B consolidation/controller/verify.py
/usr/bin/python3 -B studies/controller-architecture/audit.py
bash compact-kit/rebuild.sh verify
bash manufacturing/harnesses/rebuild.sh --audit
python3 -B studies/coupled-validation/run.py --check
sh firmware/kit/verify.sh
sh consolidation/source-integration/check.sh
