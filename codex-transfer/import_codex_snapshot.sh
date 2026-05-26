#!/usr/bin/env bash
set -euo pipefail

# Import a Codex snapshot created by export_codex_snapshot.sh.
# Run this on the destination Mac after installing Codex.

if [[ $# -lt 1 ]]; then
  echo "Usage: bash import_codex_snapshot.sh /path/to/codex-local-snapshot-YYYYMMDD-HHMMSS.tar.gz" >&2
  exit 1
fi

ARCHIVE="$1"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
WORK_ROOT="${WORK_ROOT:-$HOME/Documents/Codex}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_ROOT="$HOME/codex-import-backups/$STAMP"

if [[ ! -f "$ARCHIVE" ]]; then
  echo "Archive not found: $ARCHIVE" >&2
  exit 1
fi

echo "This will import:"
echo "  $ARCHIVE"
echo
echo "Destination paths:"
echo "  Codex home: $CODEX_HOME"
echo "  Work root:  $WORK_ROOT"
echo
echo "Close Codex on this Mac before continuing."
echo "Existing destination folders will be moved to:"
echo "  $BACKUP_ROOT"
echo
read -r -p "Type YES to import: " CONFIRM
if [[ "$CONFIRM" != "YES" ]]; then
  echo "Cancelled."
  exit 0
fi

mkdir -p "$BACKUP_ROOT"

if [[ -f "$CODEX_HOME/auth.json" ]]; then
  cp "$CODEX_HOME/auth.json" "$BACKUP_ROOT/auth.json.from-destination"
fi

if [[ -e "$CODEX_HOME" ]]; then
  mv "$CODEX_HOME" "$BACKUP_ROOT/.codex.before-import"
fi

if [[ -e "$WORK_ROOT" ]]; then
  mkdir -p "$HOME/Documents"
  mv "$WORK_ROOT" "$BACKUP_ROOT/Codex.before-import"
fi

mkdir -p "$HOME/Documents"
tar -xzf "$ARCHIVE" -C "$HOME"

if [[ -f "$BACKUP_ROOT/auth.json.from-destination" && ! -f "$CODEX_HOME/auth.json" ]]; then
  mkdir -p "$CODEX_HOME"
  cp "$BACKUP_ROOT/auth.json.from-destination" "$CODEX_HOME/auth.json"
  chmod 600 "$CODEX_HOME/auth.json" || true
fi

echo
echo "Import complete."
echo "Backups are in: $BACKUP_ROOT"
echo "Open Codex and sign in again if asked."

