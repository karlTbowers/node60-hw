#!/bin/zsh
# build.sh -- the silkscreen pass of 2026-12-08 on the repo's node60.kicad_pcb, in place: hide the designators
# nobody needs (silk_hide.py), then move each remaining designator that is not clear where it stands to the nearest
# free spot (the 2026-11-13 run's silk_export.py, silk_place.py in "keep" mode, silk_apply.py), refill, DRC.
# silk_place.json is the record of the moves it made on 2026-12-08. Close KiCad's PCB editor first.
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
H=${0:A:h}; ROOT=$(git -C $H rev-parse --show-toplevel); P=$ROOT/placement/2026-11-13-kicad-happy-fixes; T=$(mktemp -d); F='swig|Debug|assert'
cd $ROOT
$KPY $H/silk_hide.py node60.kicad_pcb node60.kicad_pcb 2>&1 | grep -Ev $F
$KPY $P/silk_export.py node60.kicad_pcb $T/silk.json 2>&1 | grep -Ev $F
$KPY $P/silk_place.py $T/silk.json $H/silk_place.json 6 keep 2>&1 | grep -Ev $F
$KPY $P/silk_apply.py node60.kicad_pcb $H/silk_place.json node60.kicad_pcb 2>&1 | grep -Ev $F
# The board's own text on both sides (name, version, write-on blocks, LED, connector and strap labels): legend.py
# draws it as the groups TOP_LEGEND and BOTTOM_LEGEND and replaces them on a re-run.
$KPY $H/legend.py node60.kicad_pcb node60.kicad_pcb 2>&1 | grep -Ev $F
kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json --units mm -o $T/drc.json node60.kicad_pcb 2>/dev/null | tail -3
python3 -c "
import json,collections; d=json.load(open('$T/drc.json'))
print({k:dict(collections.Counter((v['severity'],v['type']) for v in d.get(k,[]))) for k in ('violations','unconnected_items','schematic_parity')})"
