#!/usr/bin/env bash
# Reproducible GIMP 2.10 generator for the Scaffold Global Health banner suite.
#
# Usage:
#   ./source/gimp/generate_banner.sh                # updates source/gimp/banner.xcf + assets/banners/*
#   ./source/gimp/generate_banner.sh /path/to/out   # writes all outputs into a custom directory

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
GEOJSON="${SCRIPT_DIR}/../data/ne_50m_land.geojson"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 not found." >&2
  exit 1
fi

if ! command -v gimp-console >/dev/null 2>&1; then
  echo "Error: gimp-console not found. Please install GIMP 2.10." >&2
  exit 1
fi

if [[ ! -f "$GEOJSON" ]]; then
  echo "Error: Natural Earth land data not found at ${GEOJSON}" >&2
  exit 1
fi

TMP_SVG_DIR="$(mktemp -d)"
TMP_OUT=""
cleanup() {
  rm -rf "$TMP_SVG_DIR"
  [[ -n "$TMP_OUT" ]] && rm -rf "$TMP_OUT"
}
trap cleanup EXIT

python3 "${SCRIPT_DIR}/generate_banner_layers.py" \
  --geojson "$GEOJSON" \
  --out-dir "$TMP_SVG_DIR"

if [[ $# -ge 1 ]]; then
  OUT_DIR="$1"
  mkdir -p "$OUT_DIR"
  OUT_DIR="$(cd "$OUT_DIR" && pwd)"
  gimp-console -i \
    -b "(begin (load \"${SCRIPT_DIR}/generate_banner.scm\") (generate-banner \"${TMP_SVG_DIR}/\" \"${OUT_DIR}/\"))" \
    -b "(gimp-quit 0)"
else
  TMP_OUT="$(mktemp -d)"
  gimp-console -i \
    -b "(begin (load \"${SCRIPT_DIR}/generate_banner.scm\") (generate-banner \"${TMP_SVG_DIR}/\" \"${TMP_OUT}/\"))" \
    -b "(gimp-quit 0)"
  mkdir -p "${REPO_ROOT}/assets/banners"
  mv "${TMP_OUT}/banner.xcf" "${SCRIPT_DIR}/banner.xcf"
  mv "${TMP_OUT}"/*.png "${REPO_ROOT}/assets/banners/"
fi
