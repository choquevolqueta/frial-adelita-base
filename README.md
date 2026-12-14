# Frial Adelita Base - Asistente RAG

Versión base del asistente de **Frial Adelita** (carnicería dedicada
exclusivamente a la carne de cerdo en La Paz, Bolivia)
construida con **FastAPI + LangChain + Gemini + Chroma**. Es el punto de partida
para el proyecto final: cumple las piezas mínimas de un RAG (configuración,
corpus, indexador, cadena, prompts, seguridad, métricas, API y tests) sin perder
de vista que el bot de producción de WhatsApp sigue siendo un proyecto aparte.

## Qué incluye

- **RAG real**: documentos → chunks → embeddings → Chroma → respuestas con citas.
- **Indexación idempotente**: IDs deterministas (sha256), solo se embeben chunks nuevos.
- **API FastAPI**: `/`, `/salud` y `POST /consulta`, con Pydantic y errores uniformes.
- **Frontend Gradio**: chat con tema oscuro que llama a la API por la red interna
  de Docker y muestra respuesta, fuentes, citas y métricas.
- **Prompts separados**: `system` con reglas + `human` con contexto delimitado.
- **3 capas contra prompt injection**: roles, `<contexto>` y detección de patrones.
- **Métricas**: latencia por etapa, tokens, costo estimado y registro JSONL.
- **Tests**: utilidades, métricas, seguridad, prompts, indexador, cadena y API.
- **Corpus editable**: documentos `.md`/`.txt` que vos escribís.
- **Datos exactos desde SQLite**: precios y horarios en una base dummy editable,
  lista para reemplazar por la base real.
- **Representante configurable**: el destinatario de los avisos sale de `.env`.

## Estructura

```
Frial_Adelita_Base/
├─ api/                 # FastAPI (main, esquemas, errores, Dockerfile)
├─ src/                 # configuración, LLM, prompts, RAG, métricas, seguridad
├─ docs/
│  ├─ corpus/           # documentos que alimentan el RAG
│  └─ como_escribir_corpus.md
├─ data/                # base SQLite dummy (precios/horarios) + README
├─ frontend/            # chat Gradio oscuro (main.py, Dockerfile, requirements)
├─ scripts/             # crear_db_dummy.py, entrypoint.sh, iniciar.ps1, iniciar.sh
├─ tests/               # pruebas sin necesidad de API key
├─ logs/                # registro_rag.jsonl (generado)
├─ compose.yml          # API + frontend + volúmenes persistentes (Chroma y datos)
├─ .dockerignore        # contexto de build de la API (la raíz)
├─ requirements.txt
├─ .env.example
└─ pytest.ini
```

## Requisitos

- Python 3.13 (probado con 3.13.17).
- Una API key de Gemini (Google AI Studio).
- Docker Desktop (opcional, recomendado para la demo con contenedores).

## Versión de Python

`requirements.txt` solo lista paquetes: **no puede fijar el intérprete**. El
intérprete lo fija el entorno virtual cuando se crea:

```bash
py -3.13 -m venv venv        # Windows
python3.13 -m venv venv      # macOS / Linux
```

Una vez activado, `python` es el del venv (3.13.17). Podés verificarlo con:

```bash
python --version
cat venv/pyvenv.cfg          # Windows: type venv\pyvenv.cfg
```

El archivo `.python-version` (con `3.13`) lo usan `uv` y `pyenv` para elegir la
misma versión. Los scripts `iniciar.ps1` / `iniciar.sh` prueban `py -3.13`
primero y usan el Python del venv por ruta absoluta.

Si el `python` global de tu máquina es otra versión (por ejemplo 3.15), no
importa: mientras el venv esté activado, el proyecto usa 3.13.

## Demo con Docker (recomendado)

La API y el frontend se pueden levantar completos con Docker Compose. No hace
falta instalar Python, Chroma ni dependencias en el host; solo Docker Desktop
y el `.env` con la API key.

```bash
cp .env.example .env        # si todavía no existe; completar GOOGLE_API_KEY
docker compose up --build
```

Arquitectura:

```
Navegador :8080
      │
      ▼
Frontend Gradio (tema oscuro) ──HTTP──► API FastAPI :8000
                                              │
                                              ▼
                                     RAG + Gemini + Chroma + SQLite
```

El navegador habla solo con Gradio; Gradio llama a la API por la red interna de
Docker (`http://api:8000`). La API key queda solo en el contenedor `api`.

Qué pasa al arrancar el contenedor de la API (`scripts/entrypoint.sh`):

1. Si falta `data/frial_adelita.db` (la ruta dummy por defecto), la crea con
   los datos de `src/datos_dummy.py`.
2. Ejecuta `python -m src.rag_indexer --sincronizar`: indexa chunks nuevos y
   borra los obsoletos. Si el corpus no cambió, no gasta tokens de embeddings.
3. Levanta Uvicorn en `0.0.0.0:8000`.

Así el RAG queda activo en cada inicio o reinicio del contenedor. Los datos
persisten en volúmenes de Docker:

- `chroma_data` → `/app/chroma_db` (índice vectorial).
- `datos_data` → `/app/data` (base SQLite de precios y horarios).
- `./logs` → `/app/logs` (registro JSONL en el host).

Abrir:

- **Frontend Gradio (tema oscuro):** <http://localhost:8080>
- **Swagger / prueba de la API:** <http://localhost:8000/docs>
- **Salud:** <http://localhost:8000/salud>

Preguntas de ejemplo para el chat:

- ¿Hacen delivery?
- ¿Cuánto cuesta el kilo de pierna?
- ¿Qué medios de pago aceptan?
- ¿Cómo reservo un pedido?
- ¿Cuál es el horario de atención?

Ejemplo de consulta directa a la API:

```bash
curl -X POST http://127.0.0.1:8000/consulta \
  -H "Content-Type: application/json" \
  -d '{"pregunta": "¿Hacen delivery?", "k": 4}'
```

Comandos útiles:

```bash
# Ver logs del arranque (incluye la indexación)
docker compose logs -f api
docker compose logs -f frontend

# Recrear los contenedores tras cambiar el corpus o el código
docker compose up -d --build

# Regenerar la base dummy dentro del contenedor (si editaste src/datos_dummy.py)
docker compose exec api python scripts/crear_db_dummy.py

# Bajar conservando el índice y la base
docker compose down

# Bajar y borrar los volúmenes: al volver a subir se regenera todo
docker compose down -v
docker compose up --build
```

Notas:

- El `.env` no se copia a la imagen: Docker lo pasa como variables de entorno
  solo al contenedor de la API.
- La API y el frontend corren como usuario no root (`app`, UID 10001).
- Si cambiás documentos de `docs/corpus/`, reconstruí la imagen
  (`docker compose up -d --build`) para que el arranque sincronice el índice.
- Si usás una base real, montala en el contenedor y apuntá `DB_DATOS` a esa
  ruta (por ejemplo `/app/data/real.db`). No ejecutes `crear_db_dummy.py` en
  ese caso.
- Los tests no están dentro de la imagen; se corren en el host con `pytest -q`.

### Si Gemini tarda o responde 503

Los modelos `gemini-3.8-flash` y `gemini-3.6-flash` pueden devolver
`503 UNAVAILABLE` ("high demand") de forma temporal; LangChain reintenta y la
consulta parece colgarse. Si pasa, cambiá en `.env`:

```env
MODELO_CHAT=gemini-2.5-flash
```

y recreá la API:

```bash
docker compose up -d --force-recreate api
```

El frontend muestra un aviso de timeout si la API tarda demasiado.

## Puesta en marcha (manual)

**Windows** (PowerShell o CMD):

```bat
py -3.13 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

**macOS / Linux / Git Bash:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Después, en la terminal con el venv activado:

```bash
# Editar .env y completar GOOGLE_API_KEY (y REPRESENTANTE si querés)

# Crear la base dummy de precios y horarios
python scripts/crear_db_dummy.py

# Indexar el corpus
python -m src.rag_indexer

# Levantar la API
uvicorn api.main:app --reload --port 8000
```

Documentación interactiva: <http://127.0.0.1:8000/docs>

## Arranque automático

Si no querés acordarte de activar el venv, usá los scripts. Detectan Python
3.13+, crean el entorno si falta, instalan dependencias y levantan la API.

**Windows:**

```powershell
powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1
# Con indexación:
powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1 -Indexar
```

**macOS / Linux / Git Bash:**

```bash
bash scripts/iniciar.sh
# Con indexación:
bash scripts/iniciar.sh --indexar
```

Otros flags: `--reinstalar` (borra y recrea el venv), `--solo-entorno` (no
levanta la API), `--puerto 8001`.

## Si `python` no funciona en Windows

Es un problema común de Windows, no del proyecto: el comando `python` puede
apuntar al **alias de Microsoft Store** (`...\WindowsApps\python.exe`) antes que
al Python real. Ese alias muestra “Python was not found…” aunque Python esté
instalado.

Opciones:

1. Usá `py -3.13` en vez de `python` (o los scripts de arriba).
2. Activá el venv: dentro del venv, `python` funciona.
3. Desactivá los alias en **Configuración → Aplicaciones → Configuración
   avanzada de aplicaciones → Alias de ejecución de aplicaciones** y apagá
   `python.exe` y `python3.exe`.
4. Reordená el PATH para que `C:\Users\<usuario>\AppData\Local\Python\bin`
   quede antes que `WindowsApps`.

## Alternativa con uv (opcional)

Si tenés [`uv`](https://docs.astral.sh/uv/), podés saltear el venv manual:

```bash
uv venv --python 3.13
uv pip install -r requirements.txt
uv run python scripts/crear_db_dummy.py
uv run python -m src.rag_indexer
uv run uvicorn api.main:app --port 8000
```

## Endpoints

```bash
GET  /         # bienvenida
GET  /salud    # estado + modelos configurados
POST /consulta # pregunta al RAG
```

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8000/consulta \
  -H "Content-Type: application/json" \
  -d '{"pregunta": "¿Hacen delivery?", "k": 4}'
```

Respuesta (resumida):

```json
{
  "respuesta": "No hacemos delivery; la venta es en el local [1].",
  "fuentes": ["02_delivery.md"],
  "citas": [{"numero": 1, "fuente": "02_delivery.md", "fragmento": "..."}],
  "metricas": {"tiempo_total_ms": 850.2, "tokens": {...}, "costo_estimado_usd": 0.0004}
}
```

## Comandos del indexador

```bash
python -m src.rag_indexer                  # agrega chunks nuevos
python -m src.rag_indexer --sincronizar    # además borra chunks obsoletos
python -m src.rag_indexer --reiniciar      # borra todo y reindexa
python -m src.rag_indexer --inspeccionar   # lista lo guardado
```

## Probar la cadena por consola

```bash
python -m src.rag_cadena "¿Hacen delivery?"
python -m src.rag_cadena "¿Qué medios de pago aceptan?" --k 3
python -m src.rag_cadena "¿Hacen delivery?" --lcel   # variante LCEL, sin seguridad
```

## Tests

```bash
pytest -q
```

Los tests no llaman a Gemini: usan stubs y una base vectorial falsa. No
necesitan API key ni conexión.

## Cómo agregar conocimiento

1. Creá un `.md` (recomendado) o `.txt` en `docs/corpus/`.
2. Escribí un tema por archivo, con párrafos autocontenidos.
3. Reindexá: `python -m src.rag_indexer`.
4. Si borraste o cambiaste documentos: `python -m src.rag_indexer --sincronizar`.

Guía completa: [`docs/como_escribir_corpus.md`](docs/como_escribir_corpus.md).

**Importante:** precios, stock, horario real y pedidos **no** van al corpus; esos
datos exactos se consultan en la base de datos o se confirman con el
representante de ventas. El RAG es para políticas, procedimientos y
explicaciones estables.

## Datos exactos: base dummy

`data/frial_adelita.db` es una SQLite de ejemplo con precios y horarios. Se
genera con:

```bash
python scripts/crear_db_dummy.py
```

Para editarla, cambiá `PRECIOS`, `HORARIOS` y `FECHAS_ESPECIALES` en
`src/datos_dummy.py` y volvé a ejecutar el script. Revisá los valores iniciales
antes de usarlos: son de ejemplo.

El RAG lee esa base con `src/datos.py` (solo lectura) y arma el bloque
`<datos_exactos>` del prompt. Si la base no existe, el bot sigue funcionando y
avisa que no hay datos cargados.

Para conectar la base real, cambiá en `.env`:

```env
DB_DATOS=ruta/a/tu/base/real.db
```

Si el esquema real cambia, adaptá las consultas en `src/datos.py`. Más detalles
en [`data/README.md`](data/README.md).

## Relación con el bot de producción

Este repo es la **base del proyecto final**. No se conecta al WhatsApp real ni
reemplaza a `chatbot_negocio` (que sigue con DeepSeek en producción). La idea es
que el RAG y la estructura de acá se puedan trasladar al bot original más
adelante, sin downgrade.

## Notas de seguridad

- La API key vive solo en `.env` (gitignored). Nunca se commitea.
- Las consultas pasan por detección de inyección antes de llegar al LLM.
- Los documentos sospechosos se descartan antes de armar el contexto.
- El prompt prohíbe revelar instrucciones y exige citar fuentes.
