#!/bin/zsh
# build.sh NETLIST OUT.kicad_pcb [BASE.kicad_pcb] -- DEC-031 on the PCB, rebuilt from main's board of 2026-12-07
# (3e786f2, or BASE). NETLIST: `kicad-cli sch export netlist --format kicadsexpr` of a schematic that has
# T1S_LINK_MCU on ball H1 (see REPORT.md: F2 cannot be reached).
#   1. the nine footprints at their poses, pads re-netted from the netlist, symbol fields synced;
#   2. hand.json: U401's north-west corner re-laid by hand, three parts nudged;
#   3. routes.json: the fifteen joins as mini_route.py laid them from jobs.json (kept, so a rebuild does not
#      depend on the router; to route again: export_copper.py, then mini_route.py COPPER jobs.json routes.json);
#   4. silk_place.json: reference texts of the new parts and of the six they displaced (silk_local.py chose which).
# The result is judged by KiCad: refill, DRC and parity under the board's own project (2026-12-04-fixups/judge.sh).
set -e
D=${0:A:h}; ROOT=$(git -C $D rev-parse --show-toplevel); NET=${1:A}; OUT=${2:A}; T=$(mktemp -d)
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
q() { grep -v "wxApp\|Debug\|swig\|assert" || true }
if [[ -n $3 ]]; then cp $3 $T/node60.kicad_pcb; else git -C $ROOT show 3e786f2:node60.kicad_pcb > $T/node60.kicad_pcb; fi
cp $ROOT/fp-lib-table $T/ && ln -s $ROOT/lib $T/lib && git -C $ROOT show HEAD:node60.kicad_pro > $T/node60.kicad_pro
cp $ROOT/node60.kicad_sch $T/ && cp -R $ROOT/sheets $T/sheets
(cd $T && $KP $ROOT/scripts/add_missing_footprints.py $NET \
   R524=152.0,42.7,0,B R523=152.0,44.0,0,B TP508=150.0,41.5,0,B \
   R526=165.6,34.4,0,B R525=165.6,35.7,0,B TP509=163.6,35.0,0,B \
   R528=168.2,34.4,0,B R527=168.2,35.7,0,B TP510=170.3,35.0,0,B 2>&1 | q | tail -1
 $KP $ROOT/scripts/apply_netlist.py node60.kicad_pcb $NET node60.kicad_pcb 2>&1 | q | tail -1
 $KP $ROOT/scripts/sync_footprint_fields.py . 2>&1 | q | grep DNP)
$KP $ROOT/placement/2026-11-12-passives/apply_attempt.py $T/node60.kicad_pcb $D/hand.json $D/routes.json $T/a.kicad_pcb 2>&1 | q | tail -1
$KP $ROOT/placement/2026-11-13-kicad-happy-fixes/silk_apply.py $T/a.kicad_pcb $D/silk_place.json $OUT 2>&1 | q | tail -1
rm -rf $T
