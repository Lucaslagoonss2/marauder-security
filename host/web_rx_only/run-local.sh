#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "$HERE/../.." && pwd)"
PYTHON="$ROOT/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then echo "Ambiente ausente; execute $ROOT/install.sh." >&2; exit 1; fi
echo "MARAUDER web — serial RX-only em http://127.0.0.1:8080"
exec "$PYTHON" "$HERE/serial_bridge_server.py"
