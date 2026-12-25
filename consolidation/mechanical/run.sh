#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
# Avoid changing the user's FreeCAD preferences during an offscreen build.
/usr/bin/python3 -B - <<'PY'
import os, subprocess, sys, tempfile
with tempfile.TemporaryDirectory() as d:
    env = dict(os.environ, HOME=d, XDG_CONFIG_HOME=d, XDG_DATA_HOME=d, XDG_CACHE_HOME=d,
               XDG_RUNTIME_DIR=d, TMPDIR=d)
    subprocess.run([sys.executable, '-B', 'fit.py'], check=True, env=env)
PY
/usr/bin/python3 -B control_bounds.py
/usr/bin/python3 -B power_bounds.py
