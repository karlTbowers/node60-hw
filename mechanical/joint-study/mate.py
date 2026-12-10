"""Mate Amphenol's plug models with the wall connectors, in walls with and without pockets.

    freecadcmd mechanical/joint-study/mate.py

Needs build/joint/board.step (kicad-cli), walls-*.step (walls.py), flat-*.step (joint.py) and the two
plug models in build/joint/plugs/ (AT06-2S.stp, ATM06-2S.stp: Amphenol's customer STEP files from
amphenol-industrial.de, downloaded 2026-12-09, not in git).

Each plug is turned latch up, centred in its connector's shroud and pushed in until the connector's
pins meet the plug's front face (the models' plugs are closed there; a real one takes the pins and may
seat deeper), then measured against the wall there and 3 mm deeper. The seated depth is this search's,
not a figure from a drawing.
"""
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical/joint-study").resolve()
os.environ["NODE60_JOINT_LIB"] = "1"
sys.path.insert(0, str(HERE))
import joint as j  # noqa: E402

V, M = App.Vector, App.Matrix
B = j.S["board"]
board = Part.read(str(j.OUT / "board.step"))
pcb = max(board.Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength).BoundBox
shift = V(B["x0"] - pcb.XMin, B["y0"] - pcb.YMin, B["z0"] - pcb.ZMin)


def connector(c, out):
    return next(s.translated(shift) for s in board.Solids if abs(s.BoundBox.Center.x + shift.x - c["x"]) < 2
                and s.BoundBox.ZLength > 20 and (s.BoundBox.YMin + shift.y < 0 if out < 0 else s.BoundBox.YMax + shift.y > j.Y))


def at06():
    """Model: mating axis y, front at y 0, latch +z. Turned so the front points +y (into the front wall)."""
    s = Part.read(str(j.OUT / "plugs" / "AT06-2S.stp"))
    s = s.transformed(M(-1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
    # without the front seal: everything outside the body's own 15.06 x 11.6 section in the first 5 mm
    ring = j.box(-20, 20, -5.0, 1.0, -20, 20).cut(j.box(-7.535, 7.535, -5.0, 1.0, -5.805, 5.805))
    core = s.cut(ring)
    return s, core, -1.5                                                   # z offset that centres body and latch in the opening


def atm06():
    """Model: mating axis z, front at z 0, latch +y. Turned so the front points -y (into the north wall), latch up."""
    s = Part.read(str(j.OUT / "plugs" / "ATM06-2S.stp"))
    s = s.transformed(M(-1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1))
    return s, s, -1.3


def seat(core, conn, c, zoff, out, mouth):
    """Push the plug in along the wall's normal until the connector's pins meet the plug's front: the first
    step at which an overlap of more than 1 mm3 appears on the axis, deep in the shroud. (Smaller overlaps
    that travel with the plug are the models' own: seal remnants, guide ribs, the latch passing its catch.)"""
    d = 0.0
    while d < 25:
        y = mouth - out * d
        cm = core.translated(V(c["x"], y, c["z"] + zoff)).common(conn)
        if any(q.Volume > 1 and abs(q.CenterOfMass.y - mouth) > 8 and abs(q.CenterOfMass.z - c["z"]) < 2.5 for q in cm.Solids):
            return d - 0.25
        d += 0.25
    return None


for name, make, c, out, inner, wall_file, pocketed_file in (
        ("AT06-2S in an output connector (front wall)", at06, j.FRONT[2], -1, j.W, "walls-front.step", "flat-tub.step"),
        ("ATM06-2S in a T1S connector (north wall)", atm06, j.BACK[0], 1, j.YN, "walls-north.step", "flat-northpanel.step")):
    plug, core, zoff = make()
    conn = connector(c, out)
    mouth = conn.BoundBox.YMin if out < 0 else conn.BoundBox.YMax - 2.4      # ATM13: the shroud's mouth, behind its latch tab
    d = seat(core, conn, c, zoff, out, mouth)
    print(name + ":")
    if d is None:
        print("  the plug does not enter the shroud as placed")
        continue
    outer = inner + out * (j.W + j.R)
    t = j.S["cutout_types"][c["type"]]
    top = c["z"] - t["near"] + t["total"]
    walls = [(label, max(Part.read(str(j.OUT / f)).Solids, key=lambda q: q.Volume))     # the wall itself, not the connectors saved with it
             for label, f in (("11 mm wall, no pocket", wall_file), ("wall with the pocket", pocketed_file))]
    # A wall as thick as the connector is long (user, 2026-12-09: "could we make both walls flush with the end
    # of the connectors"): its outer face at the connector's furthest point, the cutout through all of it.
    tip = conn.BoundBox.YMin if out < 0 else conn.BoundBox.YMax
    flush = j.box(c["x"] - 30, c["x"] + 30, min(tip, inner), max(tip, inner), j.FZ, j.SEAT_HI)
    for k in j.keyed(c, min(tip, inner), max(tip, inner)):
        flush = flush.cut(k)
    walls.append((f"wall {abs(tip - inner):.2f} mm thick, flush with the connector's end", flush))
    print(f"  the pins meet the plug's front {d:.2f} mm inside the shroud's mouth; the real plug takes the pins and may seat deeper")
    for deeper in (0.0, 3.0):
        y = mouth - out * (d + deeper)
        seated = plug.translated(V(c["x"], y, c["z"] + zoff))
        b = seated.BoundBox
        rear = b.YMin if out < 0 else b.YMax
        print(f"  seated {d + deeper:.2f} mm in: the plug stands {abs(rear - outer):.1f} mm out of an 11 mm wall")
        over = seated.common(j.box(c["x"] - 30, c["x"] + 30, -60, 200, top, 100))
        ob = over.BoundBox
        near = ob.YMax if out < 0 else ob.YMin
        peak = max(over.Vertexes, key=lambda v: v.Point.z).Point
        print(f"    latch: top {b.ZMax - c['z']:+.2f} mm from the axis (cutout's top {top - c['z']:+.2f}); it is above the cutout's top only from "
              f"{(near - outer) * out:.1f} mm outside the wall; its highest point is {(peak.y - outer) * out:.1f} mm outside")
        for label, w in walls:
            print(f"    {label}: shared with the plug {w.common(seated).Volume:.2f} mm3, nearest {w.distToShape(seated)[0]:.2f} mm")
        if label.startswith("wall ") and "flush" in label:
            print(f"    flush wall: the latch is above the cutout's top only from {(near - tip) * out:.1f} mm outside it; "
                  f"its highest point is {(peak.y - tip) * out:.1f} mm outside; the plug stands {abs(rear - tip):.1f} mm out")
        if not deeper:
            Part.makeCompound([walls[0][1], conn, seated]).exportStep(str(j.OUT / ("mate-front.step" if out < 0 else "mate-north.step")))
            Part.makeCompound([walls[2][1], conn, seated]).exportStep(str(j.OUT / ("mate-front-flush.step" if out < 0 else "mate-north-flush.step")))
print("MATE done")
