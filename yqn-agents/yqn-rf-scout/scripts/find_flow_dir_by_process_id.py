#!/usr/bin/env python
"""Locate YQN composer flow directories by process.id."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Iterable, List

# Heavy / generated dirs that never hold source composer flows. pathlib's `**`
# glob does NOT honor .gitignore and would descend into node_modules / target
# (slow, and target/classes may even hold duplicate processDefine.json copies),
# so we walk manually and prune these. Dot-dirs (.git/.idea) are pruned too.
_PRUNE_DIRS = {
    "node_modules", "target", "build", "dist", "out", "bin",
    ".gradle", ".mvn", ".cache", "__pycache__", "coverage", ".next",
    ".git", ".idea", ".svn", ".hg",
}


def iter_process_define_files(repo_root: pathlib.Path) -> Iterable[pathlib.Path]:
    """Yield every composer/{api,process}/**/processDefine.json under repo_root,
    pruning heavy/generated directories so we don't scan the whole project."""
    for dirpath, dirnames, filenames in os.walk(repo_root):
        # Prune in place: skip heavy dirs and any hidden dir.
        dirnames[:] = [
            d for d in dirnames
            if d not in _PRUNE_DIRS and not d.startswith(".")
        ]
        if "processDefine.json" not in filenames:
            continue
        norm = dirpath.replace(os.sep, "/")
        for marker in ("/composer/api", "/composer/process"):
            if marker + "/" in norm or norm.endswith(marker):
                yield pathlib.Path(dirpath) / "processDefine.json"
                break


def find_flow_dirs(repo_root: pathlib.Path, process_id: str) -> List[pathlib.Path]:
    matches: List[pathlib.Path] = []
    for process_define_path in iter_process_define_files(repo_root):
        try:
            data = json.loads(process_define_path.read_text())
        except Exception:
            continue
        current_id = data.get("process", {}).get("id")
        if str(current_id) == process_id:
            matches.append(process_define_path.parent.resolve())
    return sorted(set(matches))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find composer api/process directory paths by process.id."
    )
    parser.add_argument("process_id", help="Target process.id")
    parser.add_argument(
        "repo_root",
        nargs="?",
        default=".",
        help="Repository root path, defaults to current working directory",
    )
    args = parser.parse_args()

    repo_root = pathlib.Path(args.repo_root).resolve()
    matches = find_flow_dirs(repo_root, str(args.process_id))

    if not matches:
        return 1

    for match in matches:
        print(match)
    return 0


if __name__ == "__main__":
    sys.exit(main())
