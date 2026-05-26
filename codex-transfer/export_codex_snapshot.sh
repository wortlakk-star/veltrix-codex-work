#!/usr/bin/env bash
set -euo pipefail

# Creates a portable Codex snapshot for moving to another Mac.
# Default behavior excludes auth.json and temporary/cache folders.
# It uses sqlite3 .backup for active SQLite databases, so it is safer than
# copying logs_2.sqlite while Codex is open.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${1:-$SCRIPT_DIR/exports}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
WORK_ROOT="${WORK_ROOT:-$HOME/Documents/Codex}"
STAMP="$(date +%Y%m%d-%H%M%S)"
SNAP_NAME="codex-local-snapshot-$STAMP"
ARCHIVE="$OUT_DIR/$SNAP_NAME.tar.gz"
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/codex-snapshot.XXXXXX")"

cleanup() {
  rm -rf "$STAGE"
}
trap cleanup EXIT

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 1
  }
}

backup_sqlite() {
  local src="$1"
  local dest="$2"
  if [[ -f "$src" ]]; then
    mkdir -p "$(dirname "$dest")"
    sqlite3 "$src" ".backup '$dest'"
  fi
}

need rsync
need sqlite3
need tar
need shasum

if [[ ! -d "$CODEX_HOME" ]]; then
  echo "Codex home not found: $CODEX_HOME" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
mkdir -p "$STAGE/.codex" "$STAGE/Documents"

CODEX_EXCLUDES=(
  --exclude ".tmp/"
  --exclude "tmp/"
  --exclude "cache/"
  --exclude "plugins/cache/"
  --exclude "computer-use/"
  --exclude "logs_2.sqlite*"
  --exclude "state_5.sqlite*"
)

if [[ "${INCLUDE_AUTH:-0}" != "1" ]]; then
  CODEX_EXCLUDES+=(--exclude "auth.json")
fi

echo "Copying Codex metadata from $CODEX_HOME"
rsync -a "${CODEX_EXCLUDES[@]}" "$CODEX_HOME/" "$STAGE/.codex/"

echo "Backing up active SQLite databases safely"
backup_sqlite "$CODEX_HOME/logs_2.sqlite" "$STAGE/.codex/logs_2.sqlite"
backup_sqlite "$CODEX_HOME/state_5.sqlite" "$STAGE/.codex/state_5.sqlite"

if [[ -d "$WORK_ROOT" ]]; then
  echo "Copying Codex workspaces from $WORK_ROOT"
  rsync -a \
    --exclude ".DS_Store" \
    --exclude "*/codex-transfer/exports/" \
    --exclude "*.tar.gz" \
    --exclude "*.tar.gz.sha256" \
    "$WORK_ROOT/" "$STAGE/Documents/Codex/"
fi

cat > "$STAGE/codex-snapshot-manifest.txt" <<MANIFEST
Created: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
Source home: $HOME
Codex home: $CODEX_HOME
Work root: $WORK_ROOT
Auth included: ${INCLUDE_AUTH:-0}
Import script: codex-transfer/import_codex_snapshot.sh
MANIFEST

echo "Creating archive: $ARCHIVE"
(cd "$STAGE" && tar -czf "$ARCHIVE" .codex Documents codex-snapshot-manifest.txt)
shasum -a 256 "$ARCHIVE" > "$ARCHIVE.sha256"

echo
echo "Done:"
echo "$ARCHIVE"
echo "$ARCHIVE.sha256"
echo
echo "Copy these files to the other Mac, then run:"
echo "bash codex-transfer/import_codex_snapshot.sh \"$ARCHIVE\""

