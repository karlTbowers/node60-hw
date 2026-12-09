#!/usr/bin/env python3
"""Routed length and flight time of every SPI line, from the copper (uses rmii_timing.py's path finder:
6.0 ps/mm on F/B, 7.0 ps/mm inside, via barrels by depth).

    KPY spi_lengths.py BOARD.kicad_pcb [OUT.json]      (run from the repo root)

Each line is measured in its two pieces, either side of its 33 ohm series resistor: driver pin to resistor, and
resistor to receiver pin. Stubs to test points are not on the path and are listed as the net's other copper.
"""
import json, sys
sys.path.insert(0, "placement/2026-11-02-bars/rmii")
import pcbnew
import rmii_timing as R

b = pcbnew.LoadBoard(sys.argv[1])
NET = {n.GetNetname().split("/")[-1] if not n.GetNetname().split("/")[-1] == "SW_SDO" else n.GetNetname(): n.GetNetname() for n in b.GetNetInfo().NetsByName().values()}
def net_of(ref, num): return R.pad(b, ref, num).GetNetname()
def total(net):
    return round(sum(pcbnew.ToMM(t.GetLength()) for t in b.GetTracks() if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T), 2)
def seg(ref_a, pin_a, ref_b, pin_b):
    net = net_of(ref_a, pin_a)
    assert net == net_of(ref_b, pin_b), (ref_a, pin_a, net, ref_b, pin_b, net_of(ref_b, pin_b))
    p = R.path(b, net, R.pad(b, ref_a, pin_a), R.pad(b, ref_b, pin_b))
    return {"net": net, "from": f"{ref_a}.{pin_a}", "to": f"{ref_b}.{pin_b}", **(p or {"mm": None}), "net_copper_mm": total(net)}

BUSES = {   # bus: (device, {signal: [(a, pin, b, pin), ...] driver first})
 "SPI4 -> U601 (outputs 1-2)": {"SCK": [("U401", "D15", "R409", "1"), ("R409", "2", "U601", "16")], "MOSI": [("U401", "C15", "R410", "1"), ("R410", "2", "U601", "13")],
                               "CS": [("U401", "A14", "R411", "1"), ("R411", "2", "U601", "15")], "MISO": [("U601", "14", "R608", "1"), ("R608", "2", "U401", "C17")]},
 "SPI5 -> U701 (outputs 3-4)": {"SCK": [("U401", "A16", "R412", "1"), ("R412", "2", "U701", "16")], "MOSI": [("U401", "A15", "R413", "1"), ("R413", "2", "U701", "13")],
                               "CS": [("U401", "G16", "R414", "1"), ("R414", "2", "U701", "15")], "MISO": [("U701", "14", "R708", "1"), ("R708", "2", "U401", "B13")]},
 "SPI3 -> U801 (outputs 5-6)": {"SCK": [("U401", "E14", "R415", "1"), ("R415", "2", "U801", "16")], "MOSI": [("U401", "F14", "R416", "1"), ("R416", "2", "U801", "13")],
                               "CS": [("U401", "G15", "R417", "1"), ("R417", "2", "U801", "15")], "MISO": [("U801", "14", "R808", "1"), ("R808", "2", "U401", "E15")]},
 "SPI2 -> U402 (flash)":       {"SCK": [("U401", "D2", "R418", "1"), ("R418", "2", "U402", "6")], "MOSI": [("U401", "C6", "U402", "5")],
                               "CS": [("U401", "E1", "U402", "1")], "MISO": [("U402", "2", "U401", "C2")]},
}
out = {}
for bus, sigs in BUSES.items():
    print(bus); out[bus] = {}
    for sig, parts in sigs.items():
        ps = [seg(*p) for p in parts]
        mm = sum(p["mm"] for p in ps); t = sum(p["ps"] for p in ps); vias = sum(p["vias"] for p in ps)
        layers = {}
        for p in ps:
            for k, v in p["layers"].items(): layers[k] = round(layers.get(k, 0) + v, 2)
        stub = round(sum(p["net_copper_mm"] for p in ps) - sum(v for k, v in layers.items() if k != "via" and k != "join"), 1)
        out[bus][sig] = {"mm": round(mm, 1), "ps": round(t), "vias": vias, "layers": layers, "driver_to_resistor_mm": ps[0]["mm"] if len(ps) > 1 else None, "other_copper_mm": stub, "parts": ps}
        print(f"  {sig:5s} {mm:6.1f} mm {t:5.0f} ps  vias {vias}  driver to resistor {ps[0]['mm'] if len(ps) > 1 else '-':>5} mm  stubs {stub:5.1f} mm  {layers}")
    s = out[bus]; rt = s["SCK"]["ps"] + s["MISO"]["ps"]
    print(f"  clock out + data back (SCK + MISO flight): {rt} ps; SCK - MOSI skew: {s['SCK']['ps'] - s['MOSI']['ps']} ps")
    out[bus]["round_trip_ps"] = rt; out[bus]["sck_minus_mosi_ps"] = s["SCK"]["ps"] - s["MOSI"]["ps"]
if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], "w"), indent=1)
