#!/bin/sh
set -eu

BACKEND_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_DIR=$(dirname -- "$BACKEND_DIR")

PYTHON="$PROJECT_DIR/.venv/bin/python"

if [ ! -x "$PYTHON" ]; then
    echo "The project virtual environment was not found at: $PROJECT_DIR/.venv" >&2
    echo "Create one with: python3 -m venv \"$PROJECT_DIR/.venv\"" >&2
    exit 1
fi

if ! "$PYTHON" -c "import django, weasyprint" 2>/dev/null; then
    echo "Backend dependencies are missing from: $PYTHON" >&2
    echo "Install them with:" >&2
    echo "  \"$PYTHON\" -m pip install -r \"$BACKEND_DIR/requirements.txt\"" >&2
    exit 1
fi

exec "$PYTHON" "$BACKEND_DIR/manage.py" runserver "${1:-127.0.0.1:8000}"
