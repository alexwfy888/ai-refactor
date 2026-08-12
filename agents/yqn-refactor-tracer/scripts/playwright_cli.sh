#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
launcher="${script_dir}/playwright_cli.py"
python_bin="$(command -v python3 || command -v python || true)"

if [[ -z "${python_bin}" ]]; then
  echo "Error: python3 or python is required to launch playwright-cli." >&2
  exit 1
fi

exec "${python_bin}" "${launcher}" "$@"
