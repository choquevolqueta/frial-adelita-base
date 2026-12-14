#!/usr/bin/env bash
# Crea el entorno virtual, instala dependencias y levanta la API de Frial Adelita.
#
# Uso:
#   bash scripts/iniciar.sh
#   bash scripts/iniciar.sh --indexar
#   bash scripts/iniciar.sh --reinstalar --indexar

set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"

REINSTALAR=0
INDEXAR=0
SOLO_ENTORNO=0
PUERTO="${PUERTO:-8000}"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --reinstalar)
            REINSTALAR=1
            shift
            ;;
        --indexar)
            INDEXAR=1
            shift
            ;;
        --solo-entorno)
            SOLO_ENTORNO=1
            shift
            ;;
        --puerto)
            PUERTO="${2:-8000}"
            shift 2
            ;;
        *)
            echo "Opción desconocida: $1" >&2
            exit 1
            ;;
    esac
done

PYTHON=""
for candidato in "py -3.13" "py -3" "python3.13" "python3" "python"; do
    # shellcheck disable=SC2086
    if $candidato -c 'import sys; sys.exit(0 if sys.version_info >= (3, 13) else 1)' >/dev/null 2>&1; then
        PYTHON="$candidato"
        break
    fi
done

if [[ -z "$PYTHON" ]]; then
    echo "No se encontró Python 3.13 o superior." >&2
    echo "Instalalo desde https://www.python.org/downloads/ y volvé a ejecutar este script." >&2
    exit 1
fi

if [[ "${OSTYPE:-}" == msys* || "${OSTYPE:-}" == cygwin* || "${OSTYPE:-}" == win32 ]]; then
    VENV_PY="$RAIZ/venv/Scripts/python.exe"
else
    VENV_PY="$RAIZ/venv/bin/python"
fi

if [[ "$REINSTALAR" -eq 1 && -d "$RAIZ/venv" ]]; then
    rm -rf "$RAIZ/venv"
fi

if [[ ! -f "$VENV_PY" ]]; then
    echo "Creando entorno virtual con $PYTHON..."
    # shellcheck disable=SC2086
    $PYTHON -m venv "$RAIZ/venv"
fi

echo "Instalando dependencias..."
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install -r requirements.txt

if [[ ! -f "$RAIZ/.env" ]]; then
    cp "$RAIZ/.env.example" "$RAIZ/.env"
    echo "Se creó .env. Completá GOOGLE_API_KEY antes de indexar o consultar."
fi

echo "Entorno listo: $VENV_PY"

if [[ "$INDEXAR" -eq 1 ]]; then
    "$VENV_PY" -m src.rag_indexer
fi

if [[ "$SOLO_ENTORNO" -eq 1 ]]; then
    exit 0
fi

if [[ ! -d "$RAIZ/chroma_db" ]]; then
    echo "Aviso: no existe chroma_db. Ejecutá: bash scripts/iniciar.sh --indexar"
fi

echo "Levantando API en http://127.0.0.1:$PUERTO ..."
exec "$VENV_PY" -m uvicorn api.main:app --port "$PUERTO"
