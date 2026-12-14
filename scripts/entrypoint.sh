#!/bin/sh
# Arranque del contenedor de la API de Frial Adelita.
#
# 1. Crea la base SQLite dummy si falta (solo para la ruta por defecto).
# 2. Indexa o sincroniza el corpus contra Chroma (idempotente).
# 3. Levanta Uvicorn.
#
# Así el RAG queda activo en cada inicio del contenedor, aunque el volumen
# de Chroma esté vacío o el corpus haya cambiado.

set -eu

cd /app

echo "== Frial Adelita: preparando datos y RAG =="

python - <<'PY'
from src import config

ruta = config.DB_DATOS
ruta_dummy = config.RAIZ_PROYECTO / "data" / "frial_adelita.db"

if ruta.exists():
    print(f"Base de datos exactos: {ruta}", flush=True)
elif ruta == ruta_dummy:
    print(
        "No existe la base dummy; se crea con los datos de src/datos_dummy.py ...",
        flush=True,
    )
    from src.datos_dummy import crear_db

    crear_db(ruta)
    print(f"Base dummy creada: {ruta}", flush=True)
else:
    print(
        f"Aviso: no existe DB_DATOS={ruta}. "
        "El RAG seguirá funcionando sin datos exactos.",
        flush=True,
    )
PY

echo "Indexando/sincronizando el corpus en Chroma..."
if ! python -m src.rag_indexer --sincronizar; then
    echo "ERROR: no se pudo indexar el corpus. Revisá GOOGLE_API_KEY y los logs." >&2
    exit 1
fi

echo "Levantando API en http://0.0.0.0:8000 ..."
exec uvicorn api.main:app --host 0.0.0.0 --port 8000
