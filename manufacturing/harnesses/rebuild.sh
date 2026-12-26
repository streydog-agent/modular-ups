#!/bin/sh
# Offline only. The CAD option rewrites native timestamps. Prefer a clean copy.
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
export XDG_CONFIG_HOME="$scratch"
export XDG_CACHE_HOME="$scratch"
export QT_QPA_PLATFORM=offscreen
case "${1:---audit}" in
    --cad)
        PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part \
            /usr/bin/python3 -B can_variant.py
        ;;
    --audit) ;;
    *) printf '%s\n' 'Use --cad or --audit' >&2; exit 2 ;;
esac
python3 -B stock.py
python3 -B connect.py
python3 -B traveler.py
python3 -B fixtures.py
python3 -B -c 'import audit; audit.can()'
/usr/bin/python3 -B verify.py
python3 -B draw.py
python3 -B audit.py
printf '%s\n' 'Digital comparison complete. All hardware remains on HOLD.'
