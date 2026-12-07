#!/bin/zsh
# measure.sh BOARD -- the paths the terminal rings touch (zones filled), copper_r.py at 85 C on all six layers:
# VBAT_IN from each battery terminal to its ideal-diode FET, and VBAT_PROT's loss at 3 x 20 A (the VBAT_IN rings
# cut holes in In3's VBAT_PROT plane, the GND rings in In2's and In3's).
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
W=${0:A:h}; R=${W:h}/2026-11-02-bars; L=F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu
r() { $KPY $R/power/copper_r.py "$@" --temp 85 2>/dev/null | grep -Eo "[0-9.]+ mohm" | head -1 }
echo "VBAT_IN J910 to Q201\t$(r $1 /VBAT_IN J910:1 Q201:3,4,5,6,7,8 --layers $L)"
echo "VBAT_IN J901 to Q202\t$(r $1 /VBAT_IN J901:1 Q202:3,4,5,6,7,8 --layers $L)"
$KPY $R/power/copper_r.py $1 VBAT_PROT Q203:3,4,5,6,7,8+Q204:3,4,5,6,7,8 U601:17@20+U701:17@20+U801:17@20 --temp 85 --layers $L 2>/dev/null | grep -E "drop|loads|loss|W" | grep -v "Debug\|assert" | tail -5
