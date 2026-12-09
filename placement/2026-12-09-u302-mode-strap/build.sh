#!/bin/zsh
# build.sh NETLIST OUT.kicad_pcb [BASE.kicad_pcb] -- U302's MODE/SYNC strap (R313, R314) on the PCB, rebuilt from
# the board of commit fe91fdb, or BASE. NETLIST: `kicad-cli sch export netlist --format kicadsexpr` of a
# schematic that has R313 and R314 (edit_sch.py adds them to sheets/regulators.kicad_sch).
#   1. mini_netlist.py: only R313, R314 and their nets, so nothing else on the board is touched;
#   2. the two footprints added, U302 pad 13 re-netted, symbol fields and DNP flags synced;
#   3. hand.json: their poses, pin 13's old ground track and via deleted, the new line and the two pad vias;
#   4. finish.py: their reference text hidden.
# Judge the result with zones refilled, DRC and parity under the board's own project
# (placement/2026-11-13-kicad-happy-fixes/drc.sh).
set -e
D=${0:A:h}; ROOT=$(git -C $D rev-parse --show-toplevel); NET=${1:A}; OUT=${2:A}; T=$(mktemp -d)
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
q() { grep -v "wxApp\|Debug\|swig\|assert" || true }
if [[ -n $3 ]]; then cp $3 $T/node60.kicad_pcb; else git -C $ROOT show fe91fdb:node60.kicad_pcb > $T/node60.kicad_pcb; fi
cp $ROOT/fp-lib-table $T/ && ln -s $ROOT/lib $T/lib && git -C $ROOT show HEAD:node60.kicad_pro > $T/node60.kicad_pro
cp $ROOT/node60.kicad_sch $T/ && cp -R $ROOT/sheets $T/sheets
python3 $D/mini_netlist.py $NET $T/mini.net R313 R314
(cd $T && $KP $ROOT/scripts/add_missing_footprints.py mini.net R313=109.95,43.7,270,B R314=108.75,43.7,90,B 2>&1 | q | tail -2
 $KP $ROOT/scripts/apply_netlist.py node60.kicad_pcb mini.net node60.kicad_pcb 2>&1 | q | tail -2
 $KP $ROOT/scripts/sync_footprint_fields.py . 2>&1 | q | grep DNP)
$KP $ROOT/placement/2026-11-12-passives/apply_attempt.py $T/node60.kicad_pcb $D/hand.json $OUT 2>&1 | q | tail -3
$KP $D/finish.py $OUT R313 R314 2>&1 | q | tail -1
