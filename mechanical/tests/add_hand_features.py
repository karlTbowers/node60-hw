"""Stand-in for a person editing the lid in FreeCAD: adds two features the scripts know nothing about.

Run by test_hand_edit.py on a copy of the model. Both features hang on generated geometry by name
(two edges, one face), which is what a hand edit in the GUI does and what breaks first when the
model under it changes.
"""
import os

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.openDocument(os.environ["NODE60_FCSTD"])
lid, p = doc.getObject("Lid"), doc.getObject("params")
tip = lid.Tip

# 1. A 3 mm radius on the hood's two outside corners (vertical edges above the low plate).
edges = []
for i, e in enumerate(tip.Shape.Edges, 1):
    a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
    if len(e.Vertexes) == 2 and abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6 \
            and abs(a.y - float(p.hood_y0)) < 1e-6 and min(a.z, b.z) >= float(p.low_z) - 1e-6 \
            and min(abs(a.x - float(p.hood_x0)), abs(a.x - float(p.hood_x1))) < 1e-6:
        edges.append(f"Edge{i}")
assert len(edges) == 2, edges
fillet = lid.newObject("PartDesign::Fillet", "HandFillet")
fillet.Base = (tip, edges)
fillet.Radius = 3.0
doc.recompute()

# 2. A 20 x 10 x 1 mm label recess, sketched on the hood's top face.
top = max((f for f in fillet.Shape.Faces if abs(f.normalAt(0, 0).z - 1) < 1e-6),
          key=lambda f: (round(f.BoundBox.ZMax, 3), f.CenterOfMass.y))
name = next(f"Face{i}" for i, f in enumerate(fillet.Shape.Faces, 1) if f.isSame(top))
sk = lid.newObject("Sketcher::SketchObject", "HandLabelSketch")
sk.AttachmentSupport = [(fillet, name)]
sk.MapMode = "FlatFace"
doc.recompute()
c = sk.getGlobalPlacement().inverse().multVec(top.CenterOfMass)
pts = [(c.x - 10, c.y - 5), (c.x + 10, c.y - 5), (c.x + 10, c.y + 5), (c.x - 10, c.y + 5)]
for k in range(4):
    sk.addGeometry(Part.LineSegment(V(*pts[k], 0), V(*pts[(k + 1) % 4], 0)), False)
for k in range(4):
    sk.addConstraint(Sketcher.Constraint("Coincident", k, 2, (k + 1) % 4, 1))
for k, kind in enumerate(("Horizontal", "Vertical", "Horizontal", "Vertical")):
    sk.addConstraint(Sketcher.Constraint(kind, k))
sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 20))
sk.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, 10))
sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 0, 1, pts[0][0]))
sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 0, 1, pts[0][1]))
pocket = lid.newObject("PartDesign::Pocket", "HandLabel")
pocket.Profile = sk
pocket.Length = 1.0
doc.recompute()
bad = [o.Name for o in doc.Objects if set(o.State) & {"Invalid", "Error"}]
assert not bad and lid.Shape.isValid(), bad
print(f"hand: fillet on {edges}, label sketch on {name}, volume {lid.Shape.Volume:.3f}")
doc.save()
print("hand: saved")
