#!/usr/bin/env bash
# Reproducible generator for Scaffold Global Health package hex logos (SVG + PNG).
#
# Usage:
#   ./source/hex/generate_hex.sh                # updates assets/hex/*
#   ./source/hex/generate_hex.sh /path/to/out   # writes all outputs into a custom directory

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
TOKENS="${REPO_ROOT}/tokens/tokens.json"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 not found." >&2
  exit 1
fi

if [[ $# -ge 1 ]]; then
  OUT_DIR="$1"
  mkdir -p "$OUT_DIR"
  OUT_DIR="$(cd "$OUT_DIR" && pwd)"
else
  OUT_DIR="${REPO_ROOT}/assets/hex"
fi

for script in "${SCRIPT_DIR}"/generate_*.py; do
  [[ -f "$script" ]] || continue
  python3 "$script" --tokens "$TOKENS" --out-dir "$OUT_DIR"
done
