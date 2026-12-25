#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
for side in top bottom; do
    image=Front
    if [[ "$side" = bottom ]]; then image=Underside; fi
    kicad-cli pcb render --side "$side" --quality high --width 1300 --height 1080 \
        --zoom 1.09 -o "$image.png" ../power/Power.kicad_pcb
done
