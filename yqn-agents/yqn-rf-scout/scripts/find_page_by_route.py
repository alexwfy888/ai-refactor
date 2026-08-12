#!/usr/bin/env python
"""Locate a low-code page by its frontend route.

Covers two layouts from a single route input (locate-only, no deep read):

  B3  composer/page (backend-embedded low-code page)
      <be_repo>/.../com/yqn/framework/composer/page/page_<id>/page.json
      route lives in the top-level  page.path  field; dir name carries pageId.

  B2  schema-repo (schema-driven low-code frontend)
      <schema_root>/page-configs/<x>.json  with field  pageRouter == route,
      from which pageId is read; the schema body is
      <schema_root>/schema-configs/<pageId>.json

Usage:
    find_page_by_route.py <route> [root]

Output: one JSON object per match (kind / pageId / paths). Exit 1 if none.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Iterable, List, Optional

# Heavy / generated dirs that never hold source low-code pages. os.walk + manual
# pruning avoids descending into node_modules / target (pathlib `**` ignores
# .gitignore and is slow + can match build copies). Dot-dirs are pruned too.
_PRUNE_DIRS = {
    "node_modules", "target", "build", "dist", "out", "bin",
    ".gradle", ".mvn", ".cache", "__pycache__", "coverage", ".next",
    ".git", ".idea", ".svn", ".hg",
}


def _norm_route(route: str) -> str:
    route = (route or "").strip()
    # ignore query/hash and trailing slash; compare leading-slash-insensitively
    for sep in ("?", "#"):
        if sep in route:
            route = route.split(sep, 1)[0]
    route = route.rstrip("/")
    return route.lstrip("/")


def _walk(root: pathlib.Path) -> Iterable[tuple[str, list[str], list[str]]]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in _PRUNE_DIRS and not d.startswith(".")
        ]
        yield dirpath, dirnames, filenames


def _load(path: pathlib.Path) -> Optional[dict]:
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def find_pages(root: pathlib.Path, route: str) -> List[dict]:
    target = _norm_route(route)
    matches: List[dict] = []
    for dirpath, _dirnames, filenames in _walk(root):
        norm = dirpath.replace(os.sep, "/")

        # B3: composer/page/*/page.json -> match page.path
        if "page.json" in filenames and "/composer/page" in norm:
            data = _load(pathlib.Path(dirpath) / "page.json")
            page = (data or {}).get("page") or {}
            if isinstance(page, dict) and _norm_route(str(page.get("path", ""))) == target:
                page_dir = pathlib.Path(dirpath).resolve()
                matches.append({
                    "kind": "composer-page",
                    "pageId": data.get("id") or page_dir.name,
                    "dir": str(page_dir),
                    "page_json": str(page_dir / "page.json"),
                })

        # B2: page-configs/*.json -> match pageRouter, resolve schema-configs/<pageId>.json
        if norm.endswith("/page-configs") or "/page-configs" in norm:
            schema_root = pathlib.Path(norm[: norm.index("/page-configs")]) if "/page-configs" in norm else None
            for fn in filenames:
                if not fn.endswith(".json"):
                    continue
                cfg = _load(pathlib.Path(dirpath) / fn)
                if not isinstance(cfg, dict):
                    continue
                if _norm_route(str(cfg.get("pageRouter", ""))) != target:
                    continue
                page_id = cfg.get("pageId") or cfg.get("id")
                entry = {
                    "kind": "schema-page",
                    "pageId": page_id,
                    "page_config": str((pathlib.Path(dirpath) / fn).resolve()),
                }
                if schema_root and page_id:
                    sc = (schema_root / "schema-configs" / f"{page_id}.json")
                    entry["schema_config"] = str(sc.resolve())
                    entry["schema_config_exists"] = sc.exists()
                matches.append(entry)
    # dedupe by serialized identity, stable order
    seen = set()
    uniq = []
    for m in matches:
        key = json.dumps(m, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            uniq.append(m)
    return uniq


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find a low-code page (composer/page or schema-repo) by frontend route."
    )
    parser.add_argument("route", help="Frontend route, e.g. /management/wcsSowingDeviceTaskList")
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Search root (be_repo or schema_root); defaults to cwd",
    )
    args = parser.parse_args()

    root = pathlib.Path(args.root).resolve()
    matches = find_pages(root, args.route)

    if not matches:
        return 1

    for m in matches:
        print(json.dumps(m, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
