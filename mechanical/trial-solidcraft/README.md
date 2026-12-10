# SolidCraft trial on the version 15 lid (2026-12-09)

The user asked for a trial of SolidCraft (https://solidcraft.io, open source, first released
October 2026) beside FreeCAD. This is the same provisional lid as `../freecad/model.py`, built with
`solidcraft-cli` 0.59.0 (macOS arm64, from the project's GitHub release; SHA-256 checked against
the release's list, signed with a Developer ID). The program is not in the repo: it was unpacked to
`~/Dev/solidcraft-trial/`, where the app's `.dmg` also lies, not installed. The desktop app was
not tried, and SolidCraft's MCP server was not set up.

| File | What it is |
|---|---|
| `make_script.py` | writes the two files below from `../build/params.json` |
| `lid.script.json` | the lid as 76 SolidCraft commands: 23 parameters, 7 sketches, 7 extrudes |
| `params-file.json` | the parameter values, passed with `--params-file` |
| `lid.json` | the design SolidCraft saved, as plain JSON |
| `hand-features.json` | a fillet and a recess added afterwards, standing in for hand edits |
| `sweep.py` | changes each parameter by 1 mm in both tools and checks both |

```bash
CLI=~/Dev/solidcraft-trial/cli/solidcraft-cli-0.59.0-macos-aarch64/solidcraft-cli
python3 mechanical/trial-solidcraft/make_script.py
$CLI run mechanical/trial-solidcraft/lid.script.json --params-file mechanical/trial-solidcraft/params-file.json \
     --out mechanical/build/lid-solidcraft.step --save mechanical/build/lid.sc
~/.cache/dropout/klt-venv/bin/python mechanical/checks/check_lid.py mechanical/build/lid-freecad.step mechanical/build/lid-solidcraft.step
```

## Results

The checks were fixed before building. `../checks/check_lid.py` reads each STEP file back in
CadQuery (OpenCascade) and compares it with a reference lid it builds itself from the spec, out of
boxes and cylinders by the mockup's rule, sharing no expression with either model. OpenCascade is
also FreeCAD's kernel, so only for SolidCraft is that a second kernel reading the file.

| Check | FreeCAD 1.1.4 | SolidCraft 0.59.0 |
|---|---|---|
| Built by script, no window | yes | yes, first run, 4 s |
| Every sketch fully constrained | yes | yes |
| STEP: one valid closed solid, 135,223.094 mm³ | yes | yes |
| Volume not shared with the reference lid | 0.000000 mm³ | 0.000000 mm³ |
| Volume the two lids do not share | 0.000000 mm³ | |
| Each of the 23 parameters changed by 1 mm (`sweep.py`): rebuilt, and matches the reference | 23 of 23 | 23 of 23 |
| Hand features (fillet on two hood corners, 20 x 10 x 1 recess), then a receptacle moved 4 mm, the hood 2 mm wider, the lid 1 mm thicker | survived only with `UseHasher` off; 162,235.286 mm³ | survived; 162,235.286 mm³ |
| By hand for that case | 162,235.286 mm³ | |
| One parameter changed: what changes in the saved file | a zip; unpacked, 56 lines of `Document.xml` and 10 of its 59 inner files | 2 lines of the JSON design (plus its name) |

The two hand-edited lids differ by 1.9 mm³, all of it two strips 0.048 mm wide along the recess's
long sides (measured): the recess centre was typed as y 100.3 in `hand-features.json` and taken
from the face's centre in the FreeCAD test. That is the test's input, not the tools.

The `.dmg` is notarized (`stapler validate`, `spctl`: "Notarized Developer ID"). The command-line
program has a valid signature from the same Developer ID; a bare program carries no notarization
ticket to check.

## Not tested

- The desktop app, so nothing about editing by hand, which is what FreeCAD was chosen for.
- 2D drawings in either tool (JLCCNC takes threads and tolerances from a PDF).
- Fillets on anything but two straight edges; shells, drafts, threads.
- Whether a design saved by 0.59.0 still rebuilds the same in a later release. The project's own
  disclaimer says file-format behaviour may change between releases and asks for exported files to
  be verified independently before manufacturing.

**Out of date since 2026-12-09:** the trial was run on the provisional lid. The FreeCAD model now has
three bodies with the joint, so `sweep.py` and the SolidCraft lid no longer match it; they are kept
as the record of the trial.
