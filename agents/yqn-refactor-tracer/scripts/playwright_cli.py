#!/usr/bin/env python
"""Cross-platform launcher for @playwright/cli.

Prefers npx and falls back to pnpm dlx. When using a bundled pnpm whose node
binary is not on PATH, this launcher adds the adjacent node directory first.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def has_session_arg(args: list[str]) -> bool:
    return any(arg == "--session" or arg.startswith("--session=") for arg in args)


def prepend_path(env: dict[str, str], path: Path) -> None:
    env["PATH"] = str(path) + os.pathsep + env.get("PATH", "")


def ensure_node_for_pnpm(env: dict[str, str], pnpm_path: str) -> None:
    if shutil.which("node", path=env.get("PATH")):
        return

    pnpm_dir = Path(pnpm_path).resolve().parent
    candidates = [
        pnpm_dir / ".." / "node" / "bin",
        pnpm_dir / "node" / "bin",
        pnpm_dir / ".." / "node",
        pnpm_dir / "node",
    ]
    for candidate in candidates:
        node_name = "node.exe" if os.name == "nt" else "node"
        if (candidate / node_name).is_file():
            prepend_path(env, candidate.resolve())
            return


def build_command(args: list[str], env: dict[str, str]) -> list[str]:
    npx = shutil.which("npx", path=env.get("PATH"))
    if npx:
        cmd = [npx, "--yes", "--package", "@playwright/cli", "playwright-cli"]
    else:
        pnpm = shutil.which("pnpm", path=env.get("PATH"))
        if not pnpm:
            print("Error: neither npx nor pnpm was found on PATH.", file=sys.stderr)
            print("Install Node.js/npm or make pnpm available, then retry.", file=sys.stderr)
            raise SystemExit(1)
        ensure_node_for_pnpm(env, pnpm)
        cmd = [pnpm, "dlx", "@playwright/cli"]

    session = env.get("PLAYWRIGHT_CLI_SESSION")
    if session and not has_session_arg(args):
        cmd.extend(["--session", session])
    cmd.extend(args)
    return cmd


def main(argv: list[str]) -> int:
    env = os.environ.copy()
    cmd = build_command(argv, env)
    return subprocess.call(cmd, env=env)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
