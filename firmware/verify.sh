#!/bin/sh
# Read-only comparisons with synthetic signals. No device or probe access.
set -eu
cd "$(dirname "$0")"
case "$*" in
    host) set -- --host ;;
    ''|full) set -- ;;
    *) echo "usage: sh firmware/verify.sh [host|full]" >&2; exit 2 ;;
esac
sh controls/test.sh
python3 -B controls/network/check.py "$@"
python3 -B mcu/check.py "$@"
python3 -B sync/check.py "$@"
printf '%s\n' 'Firmware review complete. No programming or power authorized. HOLD.'
