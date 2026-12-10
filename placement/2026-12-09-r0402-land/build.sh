#!/bin/sh
# Run once, from the repo root, on the board with R501 as RG1005P-1242-B-T5 and the library submodule at
# dropout-kicad-library c44546e (pull request 56): gives the 98 R_0402_1005Metric footprints the library's new land
# (update_r0402.py), moves the six GND vias that the wider pads leave under 0.15 mm (moves.json, found with
# placement/2026-12-08-gnd-via-fix/find_spots.py, ONLY=x,y STEP=0.005 RMAX=0.4), refills the zones and runs DRC.
# KiCad must be closed.
set -e
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
D=placement/2026-12-09-r0402-land
ls -a . sheets | grep -q '\.lck$' && { echo "KiCad has the project open"; exit 1; }
python3 $D/update_r0402.py node60.kicad_pcb node60.kicad_pcb
$KPY placement/2026-12-08-gnd-via-fix/apply_moves.py node60.kicad_pcb $D/moves.json node60.kicad_pcb 2>&1 | grep -Ev 'swig|Debug|assert'
git checkout -- node60.kicad_pro
kicad-cli pcb drc --refill-zones --save-board --all-track-errors --schematic-parity --severity-all --format json --units mm -o $D/drc.json node60.kicad_pcb
