#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$ROOT/.venv/bin/python" ]]; then echo "Ambiente virtual ausente. Execute ./install.sh primeiro." >&2; exit 1; fi
if [[ "${1:-}" == "--lab" ]]; then shift; exec "$ROOT/.venv/bin/python" "$ROOT/host/lab_mode.py" "$@"; fi
if [[ "${1:-}" == "--web" ]]; then shift; exec "$ROOT/.venv/bin/python" "$ROOT/host/web_rx_only/serial_bridge_server.py" "$@"; fi
exec "$ROOT/.venv/bin/python" "$ROOT/host/tui/marauder_tui_v05.py" "$@"
