#!/usr/bin/env bash
# Build all Scaffold Global Health brand derivatives from tokens/tokens.json.
#
# Usage:
#   ./scripts/build.sh           # fast token compile (< 1s)
#   ./scripts/build.sh --assets  # regenerate GIMP logos, banners & hex logos first, then compile tokens

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ "${1:-}" == "--assets" ]]; then
  echo "Regenerating GIMP logo suite..."
  "${REPO_ROOT}/source/gimp/generate_logos.sh"
  echo "Regenerating GIMP banner suite..."
  "${REPO_ROOT}/source/gimp/generate_banner.sh"
  echo "Regenerating package hex logos..."
  "${REPO_ROOT}/source/hex/generate_hex.sh"
fi

python3 "${SCRIPT_DIR}/build_brand.py"
