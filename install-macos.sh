#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(uname -s)" == "Darwin" ]] || { echo "Este instalador é somente para macOS." >&2; exit 1; }
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null || { echo "Python 3.10+ não encontrado. Instale Python para macOS e tente novamente." >&2; exit 1; }
"$PYTHON" -c 'import sys; assert sys.version_info >= (3, 10), "Python 3.10+ necessário"'
"$PYTHON" -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/python" -m pip install -r "$ROOT/requirements-macos.txt"
echo "Instalação macOS concluída. Execute ./run.sh --demo ou ./run.sh."
echo "Se a placa não aparecer, confirme a conexão USB e se o driver do adaptador serial está disponível no macOS."
