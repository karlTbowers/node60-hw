#!/bin/sh
# Run once, from the repo root, on the board as the user saved it on 2026-12-08 (3,925 vias): moves seven GND vias
# and deletes one (moves.json), refills the zones and runs DRC. KiCad must be closed.
set -e
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
D=placement/2026-12-08-gnd-via-fix
ls -a | grep -q '\.lck$' && { echo "KiCad has the project open"; exit 1; }
$KPY $D/apply_moves.py node60.kicad_pcb $D/moves.json node60.kicad_pcb 2>&1 | grep -Ev 'swig|Debug|assert'
kicad-cli pcb drc --refill-zones --save-board --all-track-errors --schematic-parity --severity-all --format json --units mm -o $D/drc.json node60.kicad_pcb
