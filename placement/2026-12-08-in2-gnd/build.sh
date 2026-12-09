#!/bin/zsh
# build.sh -- the GND flood on In2 and the stitching of 2026-12-08, in place on the repo's node60.kicad_pcb.
# Run it once, on the board of commit ca0e1f7: add_zone.py replaces its zone on a re-run, but apply_fix.py would
# add the vias of stitch.json a second time. stitch.json is the record; it was proposed by
#   $KPY placement/2026-11-02-bars/power/joins/export_copper.py BOARD copper.json
#   $KPY placement/2026-11-13-kicad-happy-fixes/stitch.py copper.json stitch.json
# on a copy with the zone added and filled. Close KiCad's PCB editor first.
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
H=${0:A:h}; ROOT=$(git -C $H rev-parse --show-toplevel); P=$ROOT/placement/2026-11-13-kicad-happy-fixes; T=$(mktemp -d); F='swig|Debug|assert'
cd $ROOT
$KPY $H/add_zone.py node60.kicad_pcb node60.kicad_pcb 2>&1 | grep -Ev $F | tail -1
$KPY $P/apply_fix.py node60.kicad_pcb $H/stitch.json node60.kicad_pcb 2>&1 | grep -Ev $F | tail -1
kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json --units mm -o $T/drc.json node60.kicad_pcb 2>/dev/null | tail -1
python3 -c "
import json,collections; d=json.load(open('$T/drc.json'))
print({k:dict(collections.Counter((v['severity'],v['type']) for v in d.get(k,[]))) for k in ('violations','unconnected_items','schematic_parity')})
for v in d['violations']:
    if v['severity']=='error': print('  ',v['type'],v['description'][:90],[(i['description'][:50],i['pos']) for i in v['items']])"
