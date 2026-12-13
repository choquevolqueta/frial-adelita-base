# Base de datos dummy

`data/frial_adelita.db` es una base SQLite de ejemplo con los **datos exactos**
que el RAG no debe inventar: precios y horarios.

## Crear o actualizar

```bash
python scripts/crear_db_dummy.py
```

Para empezar de cero:

```bash
python scripts/crear_db_dummy.py --reiniciar
```

## Editar los datos

Los valores están en `src/datos_dummy.py`:

- `PRECIOS`: corte, alias, precio en Bs/kg y disponibilidad.
- `HORARIOS`: día de la semana, hora de apertura/cierre y si atiende.
- `FECHAS_ESPECIALES`: feriados u horarios especiales.

Después de editar, volvé a ejecutar el script. Los valores iniciales son de
ejemplo: revisalos y reemplazalos por los precios y horarios reales.

## Esquema

```sql
productos(corte, alias, precio_bs_kg, disponible, actualizado_en)
horarios(dia_semana, abre, cierra, activo)
fechas_especiales(fecha, abre, cierra, cerrado, motivo)
```

`src/datos.py` lee esta base en **solo lectura** y arma un bloque de texto que
se inyecta en el prompt. Si la base no existe o está vacía, el RAG sigue
funcionando y avisa que no hay datos cargados.

## Conectar la base real

Cambiá en `.env`:

```env
DB_DATOS=ruta/a/tu/base/real.db
```

Si los nombres de tablas o columnas cambian, adaptá las consultas en
`src/datos.py`. La idea es que esta capa sea la única que sepa cómo se guardan
los datos exactos.

## Precios y horarios no van al corpus

El corpus (`docs/corpus/`) es para políticas y explicaciones estables. Los
precios, el stock y el horario real cambian todos los días y viven en esta base.
