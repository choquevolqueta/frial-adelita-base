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
├─ api/                 # FastAPI (main, esquemas, errores)
├─ src/                 # configuración, LLM, prompts, RAG, métricas, seguridad
├─ docs/
│  ├─ corpus/           # documentos que alimentan el RAG
│  └─ como_escribir_corpus.md
├─ data/                # base SQLite dummy (precios/horarios) + README
├─ scripts/             # crear_db_dummy.py
├─ tests/               # pruebas sin necesidad de API key
├─ logs/                # registro_rag.jsonl (generado)
├─ requirements.txt
├─ .env.example
└─ pytest.ini
```

## Requisitos

- Python 3.13+ (probado con 3.13.17).
- Una API key de Gemini (Google AI Studio).

## Puesta en marcha

```bash
# 1. Crear y activar el entorno
python -m venv venv
source venv/Scripts/activate        # Git Bash
# .\venv\Scripts\Activate.ps1       # PowerShell
# venv\Scripts\activate.bat         # CMD

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar la clave y el representante
cp .env.example .env
# editar .env y completar GOOGLE_API_KEY (y REPRESENTANTE si querés)

# 4. Crear la base dummy de precios y horarios
python scripts/crear_db_dummy.py

# 5. Indexar el corpus
python -m src.rag_indexer

# 6. Levantar la API
uvicorn api.main:app --reload --port 8000
```

Documentación interactiva: <http://127.0.0.1:8000/docs>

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
