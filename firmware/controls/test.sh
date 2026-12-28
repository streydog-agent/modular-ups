#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ripple/check.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror -pedantic -Wconversion -Wsign-conversion -fsyntax-only current.c receive.c examples.c
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -fsanitize=undefined -fno-sanitize-recover=all -I. monitor.c current.c receive.c test.c ../mcu/checks.c -o "$tmp/test"
"$tmp/test"
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -fsanitize=undefined -fno-sanitize-recover=all monitor.c current.c examples.c -o "$tmp/examples"
"$tmp/examples" > "$tmp/Current.csv"
diff -u Current.csv "$tmp/Current.csv"
