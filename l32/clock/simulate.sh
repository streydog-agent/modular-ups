#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
build=$(mktemp)
trap 'rm -f "$build"' EXIT
iverilog ${IVL_PATH:+-B"$IVL_PATH"} -Wall -g2012 -s phase_tb -o "$build" phase.v phase_tb.sv
vvp "$build"
