# Decisiones de diseño

## 1. Gemini para el entregable, DeepSeek para producción

El curso y la plantilla usan Gemini; el bot real usa DeepSeek. No hay conflicto:
las claves son por aplicación/entorno. Este repo usa Gemini y **no** se conecta
al WhatsApp de producción.

DeepSeek no ofrece embeddings, así que el trabajo con Gemini también sirve para
cuando se quiera llevar RAG al bot original.

## 2. RAG híbrido, no RAG total

- **Documentos** (políticas, procedimientos, FAQ larga) → RAG con citas.
- **Datos exactos y cambiantes** (precios, stock, horario real, pedidos) → base
  de datos / confirmación con el representante de ventas.

La base dummy `data/frial_adelita.db` se genera con
`python scripts/crear_db_dummy.py`; `src/datos.py` la lee en solo lectura y
arma el bloque `<datos_exactos>` del prompt. Para producción, `DB_DATOS` se
apunta a la base real y se adaptan las consultas si cambia el esquema.

Meter precios u horarios en el corpus los vuelve ambiguos y desactualizados.

## 3. Estructura por capas

- `api/`: contrato HTTP, validación y errores.
- `src/`: configuración, LLM, prompts, seguridad, indexador, cadena, datos y métricas.
- `docs/corpus/`: conocimiento editable.
- `data/`: base SQLite dummy con precios y horarios.
- `scripts/`: creación de la base dummy.
- `tests/`: red de seguridad sin llamadas reales al LLM.

## 4. Indexación idempotente

Cada chunk tiene un ID `sha256(fuente|texto)[:16]`. Reindexar no duplica y solo
se embeben los chunks nuevos. `--sincronizar` elimina los que ya no están en el
corpus; `--reiniciar` reconstruye todo.

## 5. Defensa en capas

1. `system` vs `human`: las reglas fijas no se mezclan con datos del usuario.
2. `<datos_exactos>` y `<contexto>`: delimitan los datos de la base y la
   información recuperada.
3. Regex: bloquea patrones conocidos en la pregunta y descarta documentos
   sospechosos antes de armar el prompt.

Las regex son heurísticas; no reemplazan permisos ni validación de negocio.

## 6. Observabilidad

Se mide latencia por etapa, tokens y costo estimado; se registra una línea JSONL
por consulta. El costo no incluye los embeddings del indexador.

## 7. Separación del bot de producción

Este repo no importa nada de `chatbot_negocio` y no comparte su SQLite ni su
bridge. Es un laboratorio de RAG que después se puede portar al bot real.

## 8. Representante configurable

`REPRESENTANTE` y `TELEFONO_REPRESENTANTE` viven en `.env`. Los prompts y los
mensajes de error usan la frase configurada (por defecto, "el representante de
ventas"); el teléfono queda listo para cuando se conecte la capa de envío de
WhatsApp. En el corpus se sigue hablando del rol, no de una persona fija.
