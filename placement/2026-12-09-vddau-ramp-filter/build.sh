#!/bin/zsh
# build.sh NETLIST OUT.kicad_pcb [BASE.kicad_pcb] -- C312 (22 uF on VDDAU_AON) on the PCB, rebuilt from the board of
# commit f6957b9, or BASE. NETLIST: `kicad-cli sch export netlist --format kicadsexpr` of a schematic that has C312
# (edit_sch.py cap adds it to sheets/regulators.kicad_sch).
#   1. mini_netlist.py: only C312 and its nets, so nothing else on the board is touched;
#   2. the footprint added, symbol fields synced (R301's new value comes with this sync once edit_sch.py res has run);
#   3. hand.json: its pose, the F.Cu line from TP301 and the two vias;
#   4. finish.py: its reference text hidden.
# Judge the result with zones refilled, DRC and parity under the board's own project.
set -e
D=${0:A:h}; ROOT=$(git -C $D rev-parse --show-toplevel); NET=${1:A}; OUT=${2:A}; T=$(mktemp -d)
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
q() { grep -v "wxApp\|Debug\|swig\|assert" || true }
if [[ -n $3 ]]; then cp $3 $T/node60.kicad_pcb; else git -C $ROOT show f6957b9:node60.kicad_pcb > $T/node60.kicad_pcb; fi
cp $ROOT/fp-lib-table $T/ && ln -s $ROOT/lib $T/lib && git -C $ROOT show HEAD:node60.kicad_pro > $T/node60.kicad_pro
cp $ROOT/node60.kicad_sch $T/ && cp -R $ROOT/sheets $T/sheets
python3 $D/mini_netlist.py $NET $T/mini.net C312
(cd $T && $KP $ROOT/scripts/add_missing_footprints.py mini.net C312=177.9,36.61,90,B 2>&1 | q | tail -2
 $KP $ROOT/scripts/apply_netlist.py node60.kicad_pcb mini.net node60.kicad_pcb 2>&1 | q | tail -1
 $KP $ROOT/scripts/sync_footprint_fields.py . 2>&1 | q | grep DNP)
$KP $ROOT/placement/2026-11-12-passives/apply_attempt.py $T/node60.kicad_pcb $D/hand.json $OUT 2>&1 | q | tail -2
$KP $D/finish.py $OUT C312 2>&1 | q | tail -1
# R301's value text, which the field sync leaves alone (only once the schematic has the 49.9 ohm part)
grep -q 'AC0402FR-0749R9L' $ROOT/sheets/regulators.kicad_sch && $KP $D/set_value.py $OUT R301 49.9R 2>&1 | q | tail -1
