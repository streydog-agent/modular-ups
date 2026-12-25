#!/usr/bin/env bash
# Generate only this derivative. Never replace the baseline ClockHead.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B - <<'PY'
import os, subprocess, sys, tempfile
with tempfile.TemporaryDirectory() as d:
    env = dict(os.environ, HOME=d, XDG_CONFIG_HOME=d, XDG_DATA_HOME=d, XDG_CACHE_HOME=d)
    for script in ['build.py','fit.py','margins.py','timing.py']:
        subprocess.run([sys.executable,'-B',script],check=True,env=env)
PY
