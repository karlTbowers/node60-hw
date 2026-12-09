#!/usr/bin/env python3
"""Worst-case SPI timing of the three output-switch buses and the flash bus, from the routed lengths
(spi_lengths.json) and the three data sheets. Prints, per bus, the margins at a given clock and the highest
clock at which every margin is still positive.

    python3 spi_timing.py spi_lengths.json [MHz ...]

Data sheet figures (all worst case, in ns):
  S32K3xx data sheet Rev. 14, Table 47, rows "Controller_10Mbps": they apply to every LPSPI pin combination
  that is not in Table 48 (only LPSPI0 on PTB0/PTB1/PTC8/PTC9 gets the 15 Mbps "Controller" rows), so to
  LPSPI2/3/4/5 here. fop 10 MHz; data setup tSU 36; data hold tHI 0; data valid tV 21; output hold tHO -15;
  SCK duty tSPSCK/2 +/- 3. Conditions: 30 pF load, DSE = 1, SRC = 0, input edges of 1 ns.
  TPS2HCS08-Q1 SLVSHR0, section 6.6: fSPI 8 MHz; thigh, tlow 45; tsu_SDI 15 and th_SDI 30 about the falling
  SCLK edge; td_SDO 30 from the rising SCLK edge (CSDO 30 pF). Mode 1: both sides drive on the rising edge and
  sample on the falling edge.
  IS25LP032D Rev. A16, section 9.6: tV 8 (30 pF), tOH 2, tDS 2, tDH 2; mode 0: driven on the falling edge,
  sampled on the rising edge.

MISO (read) setup:   T/2 - duty - (SCK flight) - (device output delay) - (MISO flight) - settle - tSU >= 0
  settle: the device's SDO drive strength is not in its data sheet (only VOL 0.2 V at 2 mA). If the first wave
  through the 33 ohm resistor does not carry the far end past the MCU's 0.7 x VDD threshold, the level is
  reached one reflection later: one more out-and-back of the MISO line. Taken as the worst case; 0 as the best.
MOSI (write) setup:  T/2 - duty - tV - (MOSI flight - SCK flight) - tsu_SDI >= 0
MOSI (write) hold:   T/2 - duty + tHO + (MOSI flight - SCK flight) - th_SDI >= 0
"""
import json, sys
L = json.load(open(sys.argv[1]))
freqs = [float(f) for f in sys.argv[2:]] or [8.0, 6.0, 5.0, 4.0]
MCU = dict(fmax=10.0, tSU=36.0, tHI=0.0, tV=21.0, tHO=-15.0, duty=3.0)
DEV = {"switch": dict(fmax=8.0, tOUT=30.0, tSU=15.0, tH=30.0, tHL=45.0), "flash": dict(fmax=50.0, tOUT=8.0, tSU=2.0, tH=2.0, tHL=0.45 * 20)}

def margins(bus, f, settle_worst=True):
    s = L[bus]; d = DEV["flash" if "flash" in bus else "switch"]
    half = 500.0 / f; sck, mosi, miso = s["SCK"]["ps"] / 1000, s["MOSI"]["ps"] / 1000, s["MISO"]["ps"] / 1000
    settle = 2 * miso if settle_worst else 0.0
    return {"miso_setup": half - MCU["duty"] - sck - d["tOUT"] - miso - settle - MCU["tSU"],
            "mosi_setup": half - MCU["duty"] - MCU["tV"] - (mosi - sck) - d["tSU"],
            "mosi_hold": half - MCU["duty"] + MCU["tHO"] + (mosi - sck) - d["tH"],
            "sck_high_low": half - MCU["duty"] - d["tHL"]}

def fmax(bus, settle_worst):
    d = DEV["flash" if "flash" in bus else "switch"]; lo, hi = 0.1, min(MCU["fmax"], d["fmax"])
    if min(margins(bus, hi, settle_worst).values()) >= 0: return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if min(margins(bus, mid, settle_worst).values()) >= 0: lo = mid
        else: hi = mid
    return lo

out = {}
for bus in L:
    s = L[bus]
    print(f"{bus}: SCK {s['SCK']['mm']} mm, MISO {s['MISO']['mm']} mm, out-and-back {s['round_trip_ps'] / 1000:.2f} ns")
    out[bus] = {"fmax_worst_MHz": round(fmax(bus, True), 2), "fmax_best_settle_MHz": round(fmax(bus, False), 2), "at": {}}
    print(f"   highest clock with every margin positive: {out[bus]['fmax_worst_MHz']:.2f} MHz (SDO needing one reflection), {out[bus]['fmax_best_settle_MHz']:.2f} MHz (SDO switching on the first wave)")
    for f in freqs:
        d = DEV["flash" if "flash" in bus else "switch"]
        if f > min(MCU["fmax"], d["fmax"]): continue
        m = margins(bus, f); out[bus]["at"][f] = {k: round(v, 1) for k, v in m.items()}
        print(f"   {f:4.1f} MHz: " + ", ".join(f"{k} {v:+6.1f} ns" for k, v in m.items()))
json.dump(out, open(sys.argv[1].replace("lengths", "timing"), "w"), indent=1)
