#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=undefined ripple.c test.c -lm -o "$tmp/test"
"$tmp/test"
if [ "${1:-}" = arm ]; then
    arm-none-eabi-gcc --version | head -1
    arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -Os -std=c11 -Wall -Werror -ffreestanding \
        -nostdlib -Wl,-e,current_begin -o "$tmp/window.elf" ripple.c -lgcc
    arm-none-eabi-size "$tmp/window.elf"
fi
