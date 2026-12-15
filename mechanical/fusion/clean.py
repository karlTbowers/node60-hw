"""Run inside Fusion by mechanical/build.py before anything else (user, 2026-12-15): every design the scripts write
that is open with unsaved changes is closed without saving and opened again at its latest saved version.

Looking at a design in Fusion (a camera move, hiding a component) marks it modified, and the build then refused
to touch it. The user's rule: always start from a clean state and discard those changes, without asking. Only
the designs in CFG["names"] are touched; the user's own designs beside them (node60-lid-option-1 and -2) never.
(Fusion lists node60-board twice while node60-enclosure is open, once for its link; that is left alone.)
"""
import adsk.core

CFG = __CFG__


def run(_context: str):
    app = adsk.core.Application.get()
    for name in CFG["names"]:
        docs = [d for d in list(app.documents) if d.isSaved and d.dataFile and d.dataFile.name == name
                and d.dataFile.parentFolder.name == CFG["folder"]]
        if not docs:
            print(f"clean: {name} is not open")
            continue
        modified = [d for d in docs if d.isModified]
        latest = docs[0].dataFile.latestVersion
        if not modified:
            print(f"clean: {name} has no unsaved changes (version {latest.versionNumber})")
            continue
        for d in modified:
            d.close(False)
        n = app.documents.open(latest, True)
        print(f"clean: {name}: unsaved changes discarded; open at version {latest.versionNumber}, "
              f"modified: {n.isModified}")
