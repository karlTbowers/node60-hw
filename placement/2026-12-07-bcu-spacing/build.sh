#!/bin/zsh
# build.sh OUT.kicad_pcb [BASE] -- rebuilds the board of this run from main's of 2026-12-07 (176c9a7, or BASE):
# spec.py writes the edits, apply.py applies them area by area, judge.sh refills and runs DRC and parity.
set -e
D=${0:A:h}; ROOT=$(git -C $D rev-parse --show-toplevel); OUT=${1:A}; T=$(mktemp -d)
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
if [[ -n $2 ]]; then cp $2 $OUT; else git -C $ROOT show 176c9a7:node60.kicad_pcb > $OUT; fi
python3 $D/spec.py $T
for a in A C1 C2 C3 U; do $KP $D/apply.py $OUT $T/$a.json $OUT 2>&1 | grep -v "wxApp\|memory leak"; done
$D/../2026-12-04-fixups/judge.sh $OUT ${OUT:r}.drc.json
rm -rf $T
