#!/usr/bin/env bash
set -euo pipefail

# Exports only the current Codex workspace/project folder.
# This is the safe option for parallel work on files without moving all chat history.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
OUT_DIR="${1:-$SCRIPT_DIR/exports}"
STAMP="$(date +%Y%m%d-%H%M%S)"
ARCHIVE="$OUT_DIR/codex-project-veltrix-$STAMP.tar.gz"

mkdir -p "$OUT_DIR"

tar -czf "$ARCHIVE" \
  --exclude "codex-transfer/exports" \
  -C "$(dirname "$PROJECT_DIR")" \
  "$(basename "$PROJECT_DIR")"

shasum -a 256 "$ARCHIVE" > "$ARCHIVE.sha256"

echo "Done:"
echo "$ARCHIVE"
echo "$ARCHIVE.sha256"

