#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(uname -s)" == "Linux" ]] || { echo "Este instalador é para Linux. No macOS use ./install-macos.sh; no Windows use .\\install.ps1." >&2; exit 1; }
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null || { echo "Python 3 não encontrado." >&2; exit 1; }
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "Python 3.10+ necessário")' || exit 1
if ! "$PYTHON" -c 'import venv' >/dev/null 2>&1; then echo "Módulo venv ausente. Instale o pacote Python da sua distribuição (sem sudo por este script)." >&2; exit 1; fi
"$PYTHON" -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/python" -m pip install -r "$ROOT/requirements-linux.txt"
echo "Instalação concluída. Inicie com ./run.sh --demo ou ./run.sh"
echo "LAB offline: ./run.sh --lab --list | ./run.sh --lab --scenario management-events"
echo "USB serial: verifique acesso ao grupo/dispositivo ttyUSB* ou ttyACM*; o instalador não altera permissões."
