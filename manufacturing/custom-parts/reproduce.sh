#!/bin/sh
set -eu
cd "$(dirname "$0")"
export QT_QPA_PLATFORM=offscreen
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part${PYTHONPATH:+:$PYTHONPATH}
if [ "${1:-}" = --build ]; then
    /usr/bin/python3 -B magnetic.py --build
    /usr/bin/python3 -B attachments.py --build
else
    /usr/bin/python3 -B magnetic.py --test
    /usr/bin/python3 -B magnetic.py
    /usr/bin/python3 -B attachments.py
fi
/usr/bin/python3 -B screen.py
/usr/bin/python3 -B book.py
/usr/bin/python3 -B check.py
