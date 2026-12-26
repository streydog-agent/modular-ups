#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B - <<'PY'
import os,sys,tempfile,subprocess
from pathlib import Path
base=Path.cwd()
with tempfile.TemporaryDirectory(dir=base) as d:
    os.environ.update(HOME=d,XDG_CONFIG_HOME=d,XDG_DATA_HOME=d,XDG_CACHE_HOME=d,XDG_RUNTIME_DIR=d,TMPDIR=d)
    for script in ('extract.py','build.py'):
        subprocess.run([sys.executable,'-B',str(base/script)],cwd=d,check=True)
PY

/usr/bin/python3 -B check.py
