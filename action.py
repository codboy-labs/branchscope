from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from branchscope.cli import main


def _run() -> int:
    if len(sys.argv) != 3:
        print("usage: action.py PROJECT_PATH BASE_REF", file=sys.stderr)
        return 2
    project_path, base_ref = sys.argv[1:]
    return main(
        [
            "impact",
            project_path,
            "--base",
            base_ref,
            "--format",
            "github-actions",
        ]
    )


if __name__ == "__main__":
    raise SystemExit(_run())
