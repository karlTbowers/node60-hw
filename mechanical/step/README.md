# STEP files (committed)

| File | What | Written by |
|---|---|---|
| `tub.step`, `northpanel.step`, `lid.step` | the case's three bodies, exported from the Fusion design `node60-enclosure` (the version in `../node60-enclosure.f3d.json`), enclosure frame, mm | `build.py`, after a passing reference check |
| `fit-model-board.step` | the board as printed for the fit model: slab, top-side parts, seals trimmed (see `../print/README.md`) | `print/make_print.py` |

`build/` is not committed. These copies are, so re-run the scripts and commit again after the model or the board
changes.
