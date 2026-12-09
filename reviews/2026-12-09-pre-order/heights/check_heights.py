#!/usr/bin/env python3
"""Part heights against the enclosure (the version in scripts/enclosure_geometry.py, CURRENT).

    KPY check_heights.py BOARD.kicad_pcb heights.json      (run from the repo root; heights.json from
                                                            .claude/skills/pcb-placement/scripts/part_heights.py)

Bottom side: every part against the floor under the board. Top side: every part against what is over it, the low
lid or a raised section (front band, T1S hood), and against the lid's screw bosses, which reach lower than the lid.
A part's plan outline is its courtyard's bounding box on its own side (its pads' box if it has no courtyard),
except for the three footprints in TALL: there the outline is that of the model's tall portion, measured with
model_slice.py, because their courtyards are much larger than what stands high (a horizontal header's courtyard
covers its low pin field; the debug header's covers its gull-wing leads).
"""
import json, math, sys
sys.path.insert(0, "scripts")
import pcbnew
import enclosure_geometry as G
T = pcbnew.ToMM
# footprint name: (zmin, (x0, y0, x1, y1)) = plan box, in model coordinates (y up), of the model above zmin (model_slice.py, 2026-12-09)
TALL = {"Amphenol_AT13-2P-BMxx_1x02_P5.40mm_Horizontal": (9.0, (-14.9, -30.29, 20.3, 0.79)),
        "Amphenol_ATM13-2P-BMxx_1x02_P4.20mm_Horizontal": (9.0, (-16.31, -29.4, 20.51, 0.75)),
        "Samtec_FTSH-105-01-x-DV_2x05_P1.27mm_Vertical_SMD": (0.6, (-1.715, -3.175, 1.715, 3.175))}
def tall_box(f):
    """the tall portion's box in KiCad board coordinates, or None"""
    t = TALL.get(str(f.GetFPID().GetLibItemName()))
    if not t: return None
    a = math.radians(f.GetOrientationDegrees()); c, s_ = math.cos(a), math.sin(a); px, py = T(f.GetPosition().x), T(f.GetPosition().y)
    pts = [(px + lx * c + ly * s_, py - lx * s_ + ly * c) for mx in (t[1][0], t[1][2]) for my in (t[1][1], t[1][3]) for lx, ly in [(mx, -my)]]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
b = pcbnew.LoadBoard(sys.argv[1]); H = {r["ref"]: r for r in json.load(open(sys.argv[2]))}
s = G.spec(); bd = s["board"]
bb = b.GetBoardEdgesBoundingBox(); KX0, KY1 = T(bb.GetLeft()) + 0.025, T(bb.GetBottom()) - 0.025     # outline drawn 0.05 wide
ex = lambda x: x - KX0 + bd["x0"]                    # KiCad x -> enclosure x
ey = lambda y: bd["y0"] + (KY1 - y)                  # KiCad y (down) -> enclosure y (north up)
top, bot = bd["z1"], bd["z0"]
floor = next(l["z"] for l in s["levels"] if l["label"].startswith("floor"))
low = next(l["z"] for l in s["levels"] if "lid, inside" in l["label"])
lid = s["lid_thickness"]
print(f"enclosure {s['version']}: floor to board {bot - floor:.3f} mm; board top to low lid {low - top:.3f} mm; "
      f"to the bosses {min(q['z0'] for q in s['bosses']) - top:.3f} mm; to the raised sections {s['raised'][0]['z'] - lid - top:.3f} mm")
rows = []
for f in b.GetFootprints():
    ref = f.GetReference(); h = H.get(ref, {}).get("height_mm")
    side = "F" if f.GetLayer() == pcbnew.F_Cu else "B"
    cy = f.GetCourtyard(pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd)
    box = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    tb = tall_box(f)
    kb = tb or (T(box.GetLeft()), T(box.GetTop()), T(box.GetRight()), T(box.GetBottom()))
    x0, x1 = ex(kb[0]), ex(kb[2]); y0, y1 = sorted((ey(kb[1]), ey(kb[3])))
    if tb:      # an edge connector's shroud passes out through the wall: only what is inside the enclosure counts
        x0, x1, y0, y1 = max(x0, 0.0), min(x1, s["outside"]["x"]), max(y0, 0.0), min(y1, s["outside"]["y"])
    rows.append(dict(ref=ref, side=side, h=h, x0=x0, x1=x1, y0=y0, y1=y1, tall=bool(tb), kx=T(f.GetPosition().x), ky=T(f.GetPosition().y)))
out = {"limits": {"floor": bot - floor, "low_lid": low - top, "boss": min(q["z0"] for q in s["bosses"]) - top}, "bottom": [], "top": [], "bosses": []}
print("\nBottom side against the floor:")
for r in sorted((r for r in rows if r["side"] == "B" and r["h"]), key=lambda r: -r["h"])[:6]:
    print(f"  {r['ref']:6s} {r['h']:5.2f} mm  clear {bot - floor - r['h']:5.2f} mm"); out["bottom"].append({"ref": r["ref"], "h": r["h"], "clear": round(bot - floor - r["h"], 2)})
bad = [r for r in rows if r["side"] == "B" and r["h"] and r["h"] > bot - floor]; print("  over the limit:", [r["ref"] for r in bad] or "none")
print("\nTop side against what is over each part (parts over 1.5 mm):")
for r in sorted((r for r in rows if r["side"] == "F" and r["h"] and r["h"] > 1.5 and not r["ref"].startswith("BB")), key=lambda r: -r["h"]):
    over = [q for q in s["raised"] if r["x0"] < q["x1"] and r["x1"] > q["x0"] and r["y0"] < q["y1"] and r["y1"] > q["y0"]]
    inside = [q for q in over if r["x0"] >= q["x0"] - 1e-6 and r["x1"] <= q["x1"] + 1e-6 and r["y0"] >= q["y0"] - 1e-6 and r["y1"] <= q["y1"] + 1e-6]
    if inside: lim, what = inside[0]["z"] - lid - top, inside[0]["label"]
    elif over: lim, what = low - top, f"low lid (straddles the edge of the {over[0]['label']})"
    else: lim, what = low - top, "low lid"
    # the part of a connector that is under the low lid: how far its outline reaches out of the raised section
    if inside:
        q = inside[0]; edge = min(r["x0"] - q["x0"], q["x1"] - r["x1"], r["y0"] - q["y0"]) if "hood" in q["label"] else q["y1"] - r["y1"]
        what += f" (tall part {edge:.2f} mm inside its edge)"
    reach = "" if inside or not over else f"; outline reaches {max(over[0]['x0'] - r['x0'], r['x1'] - over[0]['x1'], over[0]['y0'] - r['y0'], r['y1'] - over[0]['y1']):.2f} mm out of it"
    print(f"  {r['ref']:6s} {r['h']:6.2f} mm at ({r['kx']:.1f}, {r['ky']:.1f})  under the {what}{reach}: limit {lim:5.2f}, clear {lim - r['h']:+6.2f} mm")
    out["top"].append({"ref": r["ref"], "h": r["h"], "under": what, "limit": round(lim, 3), "clear": round(lim - r["h"], 2)})
print("\nLid bosses (diameter %.1f mm, reaching to %.3f mm above the board): top-side parts within 3 mm of one" % (s["bosses"][0]["d"], out["limits"]["boss"]))
for r in rows:
    if r["side"] != "F" or not r["h"] or r["ref"].startswith("BB"): continue
    for q in s["bosses"]:
        dx = max(r["x0"] - q["x"], 0, q["x"] - r["x1"]); dy = max(r["y0"] - q["y"], 0, q["y"] - r["y1"]); gap = math.hypot(dx, dy) - q["d"] / 2
        if gap < 3.0:
            vert = q["z0"] - top - r["h"]
            print(f"  {r['ref']:6s} {r['h']:5.2f} mm: {gap:+5.2f} mm in plan from the boss of {q['for']} at KiCad ({q['x'] - bd['x0'] + KX0:.1f}, {KY1 - (q['y'] - bd['y0']):.1f}); vertical room {vert:+5.2f} mm" + ("  <-- COLLIDES" if gap < 0 and vert < 0 else ""))
            out["bosses"].append({"ref": r["ref"], "boss_for": q["for"], "plan_gap": round(gap, 2), "vertical_room": round(vert, 2)})
json.dump(out, open(sys.argv[2].replace("heights.json", "check_heights.json"), "w"), indent=1)
