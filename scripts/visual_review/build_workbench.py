#!/usr/bin/env python3
"""Build the designer's workbench: sheets that open offline, with the colours the app has today.

    pipenv run python -m scripts.visual_review.build_workbench <name> [--proposals <file.json>] [--work-dir <dir>]

Output: <work>/workbench/<name>/, to open with a double click on distance-matrix.html. Building again under the same
name refreshes the colours and leaves the question sheets written there as they are.

The work is done by workbench/build.mjs, which loads the frontend's own colour files (frontend/node_modules needed:
run the approved ``npm ci`` first in a fresh worktree). The README, «The designer's workbench», says how to write a sheet.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

from scripts.visual_review._common import work_dir

BUILDER = Path(__file__).resolve().parent / "workbench" / "build.mjs"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="folder name, e.g. giro6-2027-01-10; the pages keep its answers apart from another folder's")
    parser.add_argument("--proposals", type=Path, help="JSON list of values to judge beside the ones in use")
    parser.add_argument("--work-dir", help="output root, outside the repository (see _common.py)")
    args = parser.parse_args()
    if not re.fullmatch(r"[\w.-]*\w", args.name):
        parser.error(f"«{args.name}» is not a folder name: letters, digits, «-», «_» and «.» only")

    command = ["node", "--disable-warning=DEP0205", str(BUILDER), "--out", str(work_dir(args.work_dir) / "workbench" / args.name)]
    if args.proposals:
        command += ["--proposals", str(args.proposals)]
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
