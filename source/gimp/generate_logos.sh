#!/usr/bin/env bash
# Reproducible GIMP 2.10 generator for the Scaffold Global Health logo suite.
#
# Usage:
#   ./source/gimp/generate_logos.sh                # updates source/gimp/logo.xcf + assets/logos/*
#   ./source/gimp/generate_logos.sh /path/to/out   # writes all outputs into a custom directory

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

if ! command -v gimp-console >/dev/null 2>&1; then
  echo "Error: gimp-console not found. Please install GIMP 2.10." >&2
  exit 1
fi

if [[ $# -ge 1 ]]; then
  OUT_DIR="$1"
  mkdir -p "$OUT_DIR"
  OUT_DIR="$(cd "$OUT_DIR" && pwd)"
  gimp-console -i \
    -b "(begin (load \"${SCRIPT_DIR}/generate_logos.scm\") (generate-logo-suite \"${OUT_DIR}/\"))" \
    -b "(gimp-quit 0)"
else
  TMP_OUT="$(mktemp -d)"
  trap 'rm -rf "$TMP_OUT"' EXIT
  gimp-console -i \
    -b "(begin (load \"${SCRIPT_DIR}/generate_logos.scm\") (generate-logo-suite \"${TMP_OUT}/\"))" \
    -b "(gimp-quit 0)"
  mkdir -p "${REPO_ROOT}/assets/logos"
  mv "${TMP_OUT}/logo.xcf" "${SCRIPT_DIR}/logo.xcf"
  mv "${TMP_OUT}"/*.png "${TMP_OUT}"/*.ico "${REPO_ROOT}/assets/logos/"
fi
