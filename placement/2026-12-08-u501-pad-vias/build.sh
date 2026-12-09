#!/bin/sh
# Run once, from the repo root, on the board with two rows of three vias in U501's pad: adds the middle row,
# refills the zones and runs DRC. KiCad must be closed.
set -e
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
D=placement/2026-12-08-u501-pad-vias
ls -a | grep -q '\.lck$' && { echo "KiCad has the project open"; exit 1; }
$KPY $D/add_row.py node60.kicad_pcb node60.kicad_pcb 2>&1 | grep -Ev 'swig|Debug|assert'
kicad-cli pcb drc --refill-zones --save-board --all-track-errors --schematic-parity --severity-all --format json --units mm -o $D/drc.json node60.kicad_pcb
