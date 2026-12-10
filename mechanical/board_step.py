#!/usr/bin/env python3
"""Export the board with its part models as STEP, as a production board: without the bench-only parts.

    python3 mechanical/board_step.py        # -> mechanical/build/joint/board.step

kicad-cli can only be told which parts to include, so the list is every reference on the board
except those in scripts/bench_only_parts.txt. Reads the board file; writes nothing but the STEP.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "mechanical" / "build" / "joint" / "board.step"


def production_refs():
    skip = {line.strip() for line in (ROOT / "scripts" / "bench_only_parts.txt").read_text().splitlines()
            if line.strip() and not line.startswith("#")}
    refs = set(re.findall(r'\(property "Reference" "([^"]+)"', (ROOT / "node60.kicad_pcb").read_text()))
    missing = skip - refs
    assert not missing, f"bench-only parts not on the board: {sorted(missing)}"
    return sorted(refs - skip), sorted(skip)


def main():
    refs, skip = production_refs()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--subst-models", "--no-dnp", "--force",
                    "--component-filter", ",".join(refs), "-o", str(OUT), str(ROOT / "node60.kicad_pcb")],
                   check=True, capture_output=True)
    print(f"{OUT.relative_to(ROOT)}: {len(refs)} references, left out: {', '.join(skip)}")


if __name__ == "__main__":
    main()
