"""Move C805 (100 nF, OUT6 to GND at J909) out of the east side block's path (user, 2026-12-15: "You move it").

The tub's east block (enclosure x 211.7 on, page x 247.85 on) sweeps under the board's south-east strip as the board
slides 15.1 mm south; C805 at page (248.55, 120.55) hit it 4.25 mm into the slide. It goes 3.45 mm west, wholly into
the B.Cu OUT6 pour beside J909 pin 1: courtyard page x 243.55-246.64 (the limit was 246.85), its body 1.95 mm from
the block. Pad 1 (OUT6) at x 244.35 lands on the OUT6 field; pad 2 (GND) at x 245.85 takes a GND via in its pad
(filled and capped) in place of the OUT6 field via at (245.55, 120.5) it would cover. Zones refilled.

Run with KiCad's Python from the repo root: python3 placement/2026-12-15-c805/move_c805.py
"""
import pcbnew

B = "node60.kicad_pcb"
NEW = (245.1, 120.55)
mm, MM = pcbnew.ToMM, pcbnew.FromMM

b = pcbnew.LoadBoard(B)
fp = b.FindFootprintByReference("C805")
old = fp.GetPosition()
assert (round(mm(old.x), 2), round(mm(old.y), 2)) == (248.55, 120.55), "C805 is not where this script expects it"
fp.SetPosition(pcbnew.VECTOR2I(MM(NEW[0]), MM(NEW[1])))

gone = 0
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "/OUT6":
        p = t.GetPosition()
        if (round(mm(p.x), 2), round(mm(p.y), 2)) == (245.55, 120.5):
            b.Remove(t); gone += 1
assert gone == 1, gone

pad2 = [p for p in fp.Pads() if p.GetNumber() == "2"][0]
assert pad2.GetNetname() == "GND"
v = pcbnew.PCB_VIA(b)
v.SetPosition(pad2.GetPosition())
v.SetWidth(MM(0.45)); v.SetDrill(MM(0.25))
v.SetNet(b.FindNet("GND"))
b.Add(v)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(B, b)
p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0].GetPosition()
print(f"C805 at {NEW}, pad 1 (OUT6) {mm(p1.x):.2f}, pad 2 (GND) {mm(pad2.GetPosition().x):.2f}; "
      f"OUT6 via at (245.55, 120.5) deleted, GND via in pad 2; zones refilled")
