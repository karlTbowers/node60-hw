#!/usr/bin/env python3
"""The board's exposed copper on its underside, in the enclosure frame: every plated pad open in B.Mask (the
bottom-side parts' pads, through-hole pads, and above all the test points), as its solder-mask opening; and the
top side's test points ("side": "F"), so the model shows them all.

Run with KiCad's own Python (it needs pcbnew), after `python3 mechanical/params.py`:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \\
        mechanical/exposed_copper.py          # -> mechanical/build/joint/exposed_bottom.json

The user asked on 2026-12-14 that the test points be modelled, so that nothing in the case that holds the board
up (the posts at the mounting holes, the ledge under its edges) sits on exposed copper. checks/board_contact.py
compares these openings with the tub's faces that touch the board; mechanical/testpoints_step.py turns the test
points' openings into thin copper bodies for the board design in Fusion.
"""
import json
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "mechanical" / "build"
OUT = BUILD / "joint" / "exposed_bottom.json"


def outline_corner(text):
    """The Edge.Cuts rectangle's start (its north-west corner in KiCad's page frame), as params.py reads it."""
    edge = [b for b in text.split("\n\t(gr_rect")[1:] if '(layer "Edge.Cuts")' in b.split("\n\t)", 1)[0]]
    assert len(edge) == 1, "the outline is no longer one rectangle"
    return tuple(float(v) for v in edge[0].split("(start ", 1)[1].split(")", 1)[0].split())


def main():
    p = json.loads((BUILD / "params.json").read_text())["params"]
    kx, ky = outline_corner((ROOT / "node60.kicad_pcb").read_text())
    to_case = lambda x, y: (round(x - kx + p["board_x0"], 4), round(p["board_y1"] - (y - ky), 4))   # noqa: E731
    board = pcbnew.LoadBoard(str(ROOT / "node60.kicad_pcb"))
    out = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        dnp = fp.IsDNP()
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue                                       # no copper: an unplated hole
            if pad.GetLayerSet().Contains(pcbnew.B_Mask):
                side, mask = "B", pcbnew.B_Mask
            elif ref.startswith("TP") and pad.GetLayerSet().Contains(pcbnew.F_Mask):
                side, mask = "F", pcbnew.F_Mask                # the top's test points, for the model only
            else:
                continue
            poly = pcbnew.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(poly, mask, pad.GetSolderMaskExpansion(mask),
                                        pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
            for i in range(poly.OutlineCount()):
                o = poly.Outline(i)
                pts = [to_case(pcbnew.ToMM(o.CPoint(k).x), pcbnew.ToMM(o.CPoint(k).y)) for k in range(o.PointCount())]
                out.append({"ref": ref, "pad": pad.GetNumber(), "net": pad.GetNetname(), "side": side,
                            "testpoint": ref.startswith("TP"), "tht": pad.HasHole(), "dnp": dnp,
                            "footprint": str(fp.GetFPID().GetUniStringLibId()), "poly": pts})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out) + "\n")
    bottom = [o for o in out if o["side"] == "B"]
    tps = {o["ref"] for o in bottom if o["testpoint"]}
    top = {o["ref"] for o in out if o["side"] == "F"}
    print(f"{OUT.relative_to(ROOT)}: {len(bottom)} openings in B.Mask, {len(tps)} of them test points; "
          f"{len(top)} test points on the top")


if __name__ == "__main__":
    main()
