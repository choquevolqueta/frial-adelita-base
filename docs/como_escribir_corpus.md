# Cómo escribir documentos para el corpus

El RAG no "aprende" solo: recupera fragmentos de los documentos que estén en
`docs/corpus/`. Cuanto mejor escritos estén, mejor responde.

## Reglas

1. **Un tema por archivo.** Ejemplos: `02_delivery.md`, `03_pagos.md`.
2. **Títulos y secciones.** Usá `#` para el título y `##` para las secciones.
3. **Párrafos autocontenidos.** Cada chunk se recupera solo; evitá "como se
   dijo arriba" o referencias a otras secciones.
4. **Repetí el tema en el texto.** "Para reservas, el cliente indica…" ayuda a
   que el fragmento tenga contexto propio.
5. **No inventes datos.** Si no sabés una política, escribí que se confirma con
   el representante de ventas; no pongas precios, horarios ni condiciones inventadas.
6. **Precios y horarios no van acá.** Cambian todos los días; esos datos salen
   de la base o se confirman con el representante de ventas.
7. **Usá los nombres que usa el cliente.** Si un corte tiene alias
   ("paleta/brazo"), mencionalos.
8. **Sin datos personales ni secretos.** Nada de teléfonos de admin, claves ni
   conversaciones reales.
9. **Markdown limpio.** Evitá tablas complejas que se corten mal al dividir.
10. **Vigencia.** Si una política cambia, actualizá el documento y reindexá.
11. **Decí "representante de ventas"**, no "equipo": es la persona/variable que
    recibe el mensaje y a la que se deriva el caso.

## Altas, cambios y bajas

- Agregar conocimiento: creá el `.md` y ejecutá `python -m src.rag_indexer`.
- Cambiar un documento: editá el archivo y reindexá. Los chunks viejos se
  eliminan con `--sincronizar`.
- Rehacer todo: `python -m src.rag_indexer --reiniciar`.
- Revisar qué quedó: `python -m src.rag_indexer --inspeccionar`.

## Qué va en RAG y qué no

| Va en RAG (documentos) | No va en RAG (datos exactos) |
|---|---|
| Políticas de delivery, pagos, reservas | Precio actual de cada corte |
| Descripción de productos y cortes | Stock disponible |
| Garantías, cambios y reclamos | Horario real de hoy |
| FAQ y explicaciones largas | Pedidos e historial de un cliente |

Los datos exactos (precios, horarios y fechas especiales) viven en la base
SQLite dummy. Ver [`../data/README.md`](../data/README.md) y
`src/datos_dummy.py` para editarlos.
