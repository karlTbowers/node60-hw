#!/usr/bin/env python3
"""Two-piece splits of the enclosure, tried against the board's top-side parts. Reads only.

    KPY mechanical/checks/two_piece.py      (run from the repo root, with KiCad's Python;
                                             heights from reviews/2026-12-09-pre-order/heights/heights.json)

A  shell (floor, south, west and east walls and the top in one piece) plus a north wall:
   the board has to slide south through the north opening, its whole depth.
B  tub (floor and three walls, as now) plus one cover (top and north wall in one piece):
   the cover comes down north of its place and slides south onto the T1S shrouds, at its
   final height all the way, since the shrouds pass through closed cutouts.

For every position along the slide, each top-side part's height is compared with what is over
it: the low lid, a raised section's inside, or a lid boss (round, as drawn). A part's plan
outline is its courtyard, or the tall portion of its model for the edge connectors and J401
(the same boxes as check_heights.py). J402 is left out: bench only, never under a lid.

This is a first look at whether the parts pass. It does not cover the seal, the bottom side
(standoffs under a sliding board) or the plug and cable clearances of a changed hood.
"""
import json
import math
import sys

sys.path.insert(0, "scripts")
import pcbnew  # noqa: E402
import enclosure_geometry as G  # noqa: E402

T = pcbnew.ToMM
HEIGHTS = "reviews/2026-12-09-pre-order/heights/heights.json"
SKIP = {"J402"}
# footprint: plan box (model coordinates, y up) of the model above 9.0 mm (0.6 mm for J401); from check_heights.py
TALL = {"Amphenol_AT13-2P-BMxx_1x02_P5.40mm_Horizontal": (-14.9, -30.29, 20.3, 0.79),
        "Amphenol_ATM13-2P-BMxx_1x02_P4.20mm_Horizontal": (-16.31, -29.4, 20.51, 0.75),
        "Samtec_FTSH-105-01-x-DV_2x05_P1.27mm_Vertical_SMD": (-1.715, -3.175, 1.715, 3.175)}
EPS = 0.05          # a part this close to a riser's inside face still counts as under the raised section


def tall_box(f):
    t = TALL.get(str(f.GetFPID().GetLibItemName()))
    if not t:
        return None
    a = math.radians(f.GetOrientationDegrees())
    c, s_ = math.cos(a), math.sin(a)
    px, py = T(f.GetPosition().x), T(f.GetPosition().y)
    pts = [(px + mx * c - my * s_, py - mx * s_ - my * c) for mx in (t[0], t[2]) for my in (t[1], t[3])]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


s = G.spec()
bd, W, O, lid = s["board"], s["wall"], s["outside"], s["lid_thickness"]
top = bd["z1"]
low = next(l["z"] for l in s["levels"] if "lid, inside" in l["label"])
band = next(r for r in s["raised"] if r["label"] == "raised front")
hood = next(r for r in s["raised"] if r["label"] == "T1S hood")
boss_z = min(q["z0"] for q in s["bosses"])

b = pcbnew.LoadBoard("node60.kicad_pcb")
H = {r["ref"]: r for r in json.load(open(HEIGHTS))}
bb = b.GetBoardEdgesBoundingBox()
KX0, KY1 = T(bb.GetLeft()) + 0.025, T(bb.GetBottom()) - 0.025        # outline drawn 0.05 wide
rows = []
for f in b.GetFootprints():
    ref, h = f.GetReference(), H.get(f.GetReference(), {}).get("height_mm")
    if f.GetLayer() != pcbnew.F_Cu or not h or ref.startswith("BB") or ref in SKIP:
        continue
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    box = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    kb = tall_box(f) or (T(box.GetLeft()), T(box.GetTop()), T(box.GetRight()), T(box.GetBottom()))
    y0, y1 = sorted((bd["y0"] + KY1 - kb[1], bd["y0"] + KY1 - kb[3]))
    rows.append(dict(ref=ref, h=h, x0=kb[0] - KX0 + bd["x0"], x1=kb[2] - KX0 + bd["x0"], y0=y0, y1=y1))


def boss_over(r, shift):
    """the boss, moved `shift` north, that stands over the part's box"""
    for q in s["bosses"]:
        dx = max(r["x0"] - q["x"], 0, q["x"] - r["x1"])
        dy = max(r["y0"] - (q["y"] + shift), 0, (q["y"] + shift) - r["y1"])
        if math.hypot(dx, dy) < q["d"] / 2:
            return q
    return None


def room(r, hood_y0, shift=0.0):
    """(room above the board over part box r, what limits it), with the top `shift` north of its place"""
    c = dict(r, y0=max(r["y0"], W))                         # a shroud outside the front wall doesn't count
    in_hood = (c["x0"] >= hood["x0"] + W - EPS and c["x1"] <= hood["x1"] - W + EPS
               and c["y0"] >= hood_y0 + W + shift - EPS)
    in_band = c["y1"] <= band["y1"] - W + shift + EPS
    lim, what = (hood["z"] - lid - top, "raised section") if in_hood or in_band else (low - top, "low lid")
    q = boss_over(c, shift)
    return (boss_z - top, f'boss of {q["for"]}') if q and boss_z - top < lim else (lim, what)


def report(bad):
    if not bad:
        print("    every part passes")
    for ref, (short, at, what) in sorted(bad.items(), key=lambda kv: -kv[1][0]):
        print(f"    {ref:5s} {short:5.2f} mm too tall under the {what} ({at:.1f} mm north of its place)")


print(f'enclosure {s["version"]["id"]}: above the board {low - top:.3f} mm to the low lid, {boss_z - top:.3f} mm to the bosses, '
      f'{hood["z"] - lid - top:.3f} mm in the raised sections')
print(f'north opening under the low lid: {low - s["levels"][0]["z"]:.1f} mm tall')

print("\nA  shell + north wall: the board slides south through the north opening")
bad, depth = {}, bd["y1"] - bd["y0"] + s["parts"]["AT13"]["shroud"] + s["insert"]["clear"]
for k in range(int(depth * 10) + 1):
    t = k * 0.1
    for r in rows:
        p = dict(r, y0=r["y0"] + t, y1=min(r["y1"] + t, O["y"]))
        if r["y0"] + t >= O["y"]:
            continue                                         # not in the shell yet
        lim, what = room(p, hood["y0"])
        if r["h"] > lim and r["h"] - lim > bad.get(r["ref"], (0,))[0]:
            bad[r["ref"]] = (r["h"] - lim, t, what)
print(f"    slide {depth:.1f} mm")
report(bad)

travel = s["parts"]["ATM13"]["shroud"] + s["insert"]["clear"]
print(f"\nB  tub + one cover (top and north wall): the cover slides {travel:.1f} mm south onto the T1S shrouds")
for label, y0 in (("hood as drawn", hood["y0"]), (f"hood {travel + 1:.1f} mm longer to the south", hood["y0"] - travel - 1)):
    bad = {}
    for k in range(int(round(travel * 10)) + 1):
        t = k * 0.1
        for r in rows:
            if r["y1"] <= t + W:
                continue                                     # south of the cover's front edge
            lim, what = room(r, y0, t)
            if r["h"] > lim and r["h"] - lim > bad.get(r["ref"], (0,))[0]:
                bad[r["ref"]] = (r["h"] - lim, t, what)
    print(f"  {label} (south edge at y {y0:.2f}):")
    report(bad)

j912, j903 = (next(r for r in rows if r["ref"] == n) for n in ("J912", "J903"))
print(f'\nT1S hood, as drawn: inside x {hood["x0"] + W:.2f} to {hood["x1"] - W:.2f}; the T1S headers\' tall parts span '
      f'x {j912["x0"]:.2f} to {j903["x1"]:.2f}: {j912["x0"] - hood["x0"] - W:+.2f} mm west, {hood["x1"] - W - j903["x1"]:+.2f} mm east')
