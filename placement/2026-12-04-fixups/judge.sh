#!/bin/zsh
# judge.sh BOARD OUT.json [DRU] -- drc.sh with an optional other node60.kicad_dru (a rule trial): zones refilled
# and saved back into BOARD, all severities, schematic parity, the committed node60.kicad_pro.
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
ROOT=$(git -C ${0:A:h} rev-parse --show-toplevel); J=${1:A:h}/judge.$$
mkdir -p $J && cp $1 $J/node60.kicad_pcb && git -C $ROOT show HEAD:node60.kicad_pro > $J/node60.kicad_pro
cp ${3:-$ROOT/node60.kicad_dru} $J/node60.kicad_dru; cp $ROOT/node60.kicad_sch $ROOT/fp-lib-table $ROOT/sym-lib-table $J/; ln -s $ROOT/sheets $J/sheets; ln -s $ROOT/lib $J/lib
$KC pcb drc --refill-zones --save-board --severity-all --schematic-parity --format json -o $2 $J/node60.kicad_pcb >/dev/null 2>&1
cp $J/node60.kicad_pcb $1; rm -rf $J
python3 -c "
import json,sys,collections;d=json.load(open(sys.argv[1]));c=collections.Counter(v['type'] for v in d['violations'] if v['severity']=='error')
print('errors',sum(c.values()),dict(c),'unconnected',len(d['unconnected_items']))
for v in d['violations']:
  if v['severity']=='error' and any(150<i['pos']['x']<162 and 36<i['pos']['y']<46 for i in v['items']): print('  near U501:',v['description'][:70],[(i['description'][:40],round(i['pos']['x'],2),round(i['pos']['y'],2)) for i in v['items']])
" $2
