"""The board in Fusion: the production board as its own design, linked into the enclosure design.

Runs inside Autodesk Fusion, sent by mechanical/build.py (--board) through mechanical/fusion/bridge.py, which put
the run's settings in place of CFG below.

    board   makes or refreshes the design CFG["board"] (a direct, not parametric, design: the board has no
            parameters of its own) from the STEP that mechanical/board_step.py writes (kicad-cli, every part's
            model, without the bench-only parts). The import goes into one component, PCBA, moved by a plain
            translation into the enclosure frame: the PCB body's lowest corner to the board corner
            (CFG["corner"], from scripts/enclosure_geometry.py's spec), as joint-study/check_fit.py and
            export_web.py place it. A refresh deletes the old PCBA and imports again; each save is a new version.
    link    in the enclosure design CFG["document"]: inserts the board design as an external reference at the
            origin and grounds it, if it is not there yet; otherwise moves the reference to the board's latest
            version. Saves the enclosure only if it changed. Refuses if it has unsaved changes.
    fit     read-only: every body of the linked board against the tub, north panel and lid (Fusion's own
            booleans on copies). Reports each overlap over 0.01 mm3 with its part and where it lies. Expected:
            each wall connector's seal, about 1 mm into its wall's inside face (Amphenol's models show the seal
            uncompressed; mechanical/README.md).

Fusion's API unit is the centimetre.
"""
import adsk.core
import adsk.fusion

CFG = __CFG__            # noqa: F821  mode (board, link, fit), project, folder, board, document, step,
                         # corner (x, y, z) mm
CM = 0.1


def wait_for_version(doc, before, timeout=120):
    """As in model.py: Fusion reports the old version number for a while after save() returns."""
    import time
    t = time.time()
    while time.time() - t < timeout:
        adsk.doEvents()
        if doc.dataFile and doc.dataFile.versionNumber > before:
            return doc.dataFile.versionNumber
        time.sleep(0.5)
    raise RuntimeError(f"the save did not show up as a new version within {timeout} s (still {before})")


def folder_of(app):
    projects = [q for q in app.data.dataProjects if q.name == CFG["project"]]
    assert projects, f"no Fusion project named {CFG['project']}"
    f = projects[0].rootFolder.dataFolders.itemByName(CFG["folder"])
    assert f, f"no folder {CFG['folder']} in {CFG['project']}"
    return f


def data_file(folder, name):
    files = [f for f in folder.dataFiles if f.name == name]
    return files[0] if files else None


def open_design(app, folder, name):
    for d in app.documents:
        if d.isSaved and d.dataFile and d.dataFile.name == name and d.dataFile.parentFolder.name == CFG["folder"]:
            d.activate()
            return d
    f = data_file(folder, name)
    return app.documents.open(f, True) if f else None


def board(app):
    folder = folder_of(app)
    f = data_file(folder, CFG["board"])
    new = f is None
    # Always a fresh tab (2026-12-15): with node60-enclosure open Fusion lists the board twice, once for the
    # enclosure's link, and an import into that copy never saved (the save showed no new version, the tab stayed
    # modified and offered only Save As; seen 2026-12-14 and 2026-12-15). A tab opened here saves normally.
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType) if new else app.documents.open(f, True)
    if doc.isModified:
        raise RuntimeError(f"{CFG['board']} has unsaved changes in Fusion: save or discard them first")
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    if new:
        design.designType = adsk.fusion.DesignTypes.DirectDesignType
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = design.rootComponent
    for i in reversed(range(root.occurrences.count)):        # a refresh: the old import goes
        root.occurrences.item(i).deleteMe()
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = "PCBA"
    im = app.importManager
    assert im.importToTarget(im.createSTEPImportOptions(CFG["step"]), occ.component), "STEP import failed"
    bodies = [b for o in occ.component.allOccurrences for b in o.bRepBodies] + list(occ.component.bRepBodies)
    pcb = max(bodies, key=lambda b: (b.boundingBox.maxPoint.x - b.boundingBox.minPoint.x) * (b.boundingBox.maxPoint.y - b.boundingBox.minPoint.y))
    lo = pcb.boundingBox.minPoint
    shift = [CFG["corner"][k] * CM - (lo.x, lo.y, lo.z)[k] for k in range(3)]
    m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create(*shift)
    occ.transform2 = m
    hi = pcb.boundingBox.maxPoint
    b = pcb.boundingBox
    print(f"board: {len(bodies)} bodies in {occ.component.allOccurrences.count} components; PCB body {(hi.x - lo.x) / CM:.2f} x "
          f"{(hi.y - lo.y) / CM:.2f} x {(hi.z - lo.z) / CM:.2f} mm, moved by {shift[0] / CM:.3f}, {shift[1] / CM:.3f}, "
          f"{shift[2] / CM:.3f} mm")
    holes = sorted({(round(f.geometry.origin.x / CM + shift[0] / CM, 2), round(f.geometry.origin.y / CM + shift[1] / CM, 2))
                    for f in pcb.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType
                    and abs(f.geometry.radius / CM - 1.6) < 0.01})
    print(f"board: 3.2 mm holes in the PCB at (enclosure frame) {holes}")
    if CFG.get("testpoints"):                               # the test points' copper (testpoints_step.py), already in
        tp = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())      # the enclosure frame
        tp.component.name = "TestPoints"
        assert im.importToTarget(im.createSTEPImportOptions(CFG["testpoints"]), tp.component), "test point import failed"
        n = sum(o.bRepBodies.count for o in tp.component.allOccurrences) + tp.component.bRepBodies.count
        print(f"board: {n} test points (exposed copper, 0.05 mm) in component TestPoints")
    before = 0 if new else doc.dataFile.versionNumber
    if new:
        doc.saveAs(CFG["board"], folder, "Production board from mechanical/board_step.py (kicad-cli, without bench-only parts)", "")
        print(f"saved {CFG['project']}/{CFG['folder']}/{CFG['board']}")
    else:
        doc.save("Board re-imported from mechanical/board_step.py")
        print(f"saved {CFG['board']}, version {wait_for_version(doc, before)}")


def link(app):
    folder = folder_of(app)
    bf = data_file(folder, CFG["board"])
    assert bf, f"no design {CFG['board']}: run build.py --board first"
    doc = open_design(app, folder, CFG["document"])
    assert doc, f"no design {CFG['document']}"
    if doc.isModified:
        raise RuntimeError(f"{CFG['document']} has unsaved changes in Fusion: save or discard them first")
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    root = design.rootComponent
    linked = [o for o in root.occurrences if o.isReferencedComponent and o.documentReference.dataFile.id == bf.id]
    if not linked:
        occ = root.occurrences.addByInsert(bf, adsk.core.Matrix3D.create(), True)
        assert occ, "insert failed"
        occ.isGrounded = True
        design.timeline.moveToEnd()                          # else the grounding's timeline item stays "rolled back"
        design.computeAll()                                  # and the next build takes it for a fault (2026-12-16)
        print(f"linked {CFG['board']} version {occ.documentReference.version} into {CFG['document']}, grounded at the origin")
        changed = True
    else:
        ref = linked[0].documentReference
        changed = ref.isOutOfDate
        if changed:
            ref.getLatestVersion()
            print(f"{CFG['board']} in {CFG['document']} moved to version {ref.version}")
        else:
            print(f"{CFG['board']} in {CFG['document']} is at the latest version ({ref.version})")
    if changed:
        before = doc.dataFile.versionNumber
        doc.save(f"Board {CFG['board']} linked at its latest version")
        print(f"saved {CFG['document']}, version {wait_for_version(doc, before)}")


def fit(app):
    doc = open_design(app, folder_of(app), CFG["document"])
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    root = design.rootComponent
    case = {n: root.occurrences.itemByName(f"{n}:1").bRepBodies.item(0) for n in CFG.get("bodies", ("Tub", "NorthPanel", "Lid"))}
    links = [o for o in root.occurrences if o.isReferencedComponent and o.documentReference.dataFile.name == CFG["board"]]
    assert links, f"{CFG['board']} is not linked into {CFG['document']}: run build.py --board"
    ref = links[0].documentReference
    bodies = []

    def walk(occ):
        bodies.extend(occ.bRepBodies)
        for c in occ.childOccurrences:
            walk(c)
    walk(links[0])
    tm = adsk.fusion.TemporaryBRepManager.get()
    hits = 0
    for name, cb in case.items():
        for b in bodies:
            if not cb.boundingBox.intersects(b.boundingBox):
                continue
            x = tm.copy(b)
            tm.booleanOperation(x, tm.copy(cb), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            v = x.volume * 1000 if x.faces.count else 0.0
            if v > 0.01:
                hits += 1
                q = x.boundingBox
                print(f"fit: {b.parentComponent.name} into {name}: {v:.1f} mm3, x {q.minPoint.x / CM:.2f} to {q.maxPoint.x / CM:.2f}, "
                      f"y {q.minPoint.y / CM:.2f} to {q.maxPoint.y / CM:.2f}, z {q.minPoint.z / CM:.2f} to {q.maxPoint.z / CM:.2f}")
    print(f"fit: {len(bodies)} board bodies (board version {ref.version}{', OUT OF DATE' if ref.isOutOfDate else ''}) "
          f"against the case, {hits} overlaps")


def run(_context: str):
    app = adsk.core.Application.get()
    {"board": board, "link": link, "fit": fit}[CFG["mode"]](app)
