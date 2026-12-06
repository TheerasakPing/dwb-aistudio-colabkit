#!/usr/bin/env bash
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
PYTHON="${DWB_PYTHON:-python3}"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Python 3.10+ is required. Install Python, then reopen this file."
  read -r -n 1 -s -p "Press any key to close..."
  echo
  exit 1
fi
if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Python 3.10 or newer is required."
  read -r -n 1 -s -p "Press any key to close..."
  echo
  exit 1
fi

VENV="$ROOT/.venv"
if [ -x "$VENV/bin/python" ] && ! "$VENV/bin/python" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  LEGACY="$ROOT/.venv-legacy"
  suffix=1
  while [ -e "$LEGACY" ] || [ -L "$LEGACY" ]; do
    LEGACY="$ROOT/.venv-legacy-$suffix"
    suffix=$((suffix + 1))
  done
  mv "$VENV" "$LEGACY"
  echo "Preserved incompatible virtual environment at $LEGACY"
fi
if [ ! -x "$VENV/bin/python" ]; then
  "$PYTHON" -m venv "$VENV"
fi
if ! "$VENV/bin/python" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "The virtual environment must use Python 3.10 or newer." >&2
  exit 1
fi
if ! "$VENV/bin/python" -c 'import PIL, jsonschema, reportlab' >/dev/null 2>&1; then
  "$VENV/bin/python" -m pip install -r "$ROOT/requirements.txt"
fi

exec "$VENV/bin/python" "$ROOT/app.py" --workspace "$ROOT" --open
