#!/bin/zsh
# build.sh NETLIST OUT.kicad_pcb [BASE.kicad_pcb] -- U501 COL (pin 2) to GND through R529 on the PCB, rebuilt
# from main's board of 2026-12-07 (8ffb09a, or BASE). NETLIST: `kicad-cli sch export netlist --format kicadsexpr`
# of a schematic that has R529 (edit_sch.py adds it to sheets/t1s.kicad_sch).
#   1. mini_netlist.py: only R529 and its two nets, so nothing else on the board is touched (the bring-up test
#      points and board-ID resistors the user places by hand stay off it, U401's pads keep their nets);
#   2. R529 at its pose, U501 pad 2 re-netted, symbol fields synced;
#   3. hand.json: the line from pin 2 to R529 and R529's ground link to R514's ground pad;
#   4. silk_place.json: the reference texts of R529 and of R523, whose text stood where R529 is now.
# Judge the result with zones refilled, DRC and parity under the board's own project.
set -e
D=${0:A:h}; ROOT=$(git -C $D rev-parse --show-toplevel); NET=${1:A}; OUT=${2:A}; T=$(mktemp -d)
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
q() { grep -v "wxApp\|Debug\|swig\|assert" || true }
if [[ -n $3 ]]; then cp $3 $T/node60.kicad_pcb; else git -C $ROOT show 8ffb09a:node60.kicad_pcb > $T/node60.kicad_pcb; fi
cp $ROOT/fp-lib-table $T/ && ln -s $ROOT/lib $T/lib && git -C $ROOT show HEAD:node60.kicad_pro > $T/node60.kicad_pro
cp $ROOT/node60.kicad_sch $T/ && cp -R $ROOT/sheets $T/sheets
python3 $D/mini_netlist.py $NET $T/mini.net R529
(cd $T && $KP $ROOT/scripts/add_missing_footprints.py mini.net R529=150.82,39.45,180,B 2>&1 | q | tail -1
 $KP $ROOT/scripts/apply_netlist.py node60.kicad_pcb mini.net node60.kicad_pcb 2>&1 | q | tail -1
 $KP $ROOT/scripts/sync_footprint_fields.py . 2>&1 | q | grep DNP)
$KP $ROOT/placement/2026-11-12-passives/apply_attempt.py $T/node60.kicad_pcb $D/hand.json $T/a.kicad_pcb 2>&1 | q | tail -1
$KP $ROOT/placement/2026-11-13-kicad-happy-fixes/silk_apply.py $T/a.kicad_pcb $D/silk_place.json $OUT 2>&1 | q | tail -1
rm -rf $T
