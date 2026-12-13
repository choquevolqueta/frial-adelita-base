"""Lectura de datos exactos (precios y horarios) desde SQLite.

La base es de SOLO LECTURA. Si el archivo no existe, si le falta una tabla o
si está vacío, se devuelve información vacía para que el RAG siga funcionando
con degradación elegante (nunca se cae por la base).

El esquema que espera este módulo es el que crea `src/datos_dummy.py`:

    productos(corte, alias, precio_bs_kg, disponible, actualizado_en)
    horarios(dia_semana, abre, cierra, activo)
    fechas_especiales(fecha, abre, cierra, cerrado, motivo)

Para conectar la base real, apuntá `DB_DATOS` a ese archivo y adaptá las
consultas si los nombres de columnas cambian.
"""

import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src import config

# Bolivia usa UTC-4 fijo, sin horario de verano.
ZONA_BOLIVIA = timezone(timedelta(hours=-4))
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]


def _conectar_solo_lectura(ruta: Path | str | None = None) -> sqlite3.Connection | None:
    destino = Path(ruta or config.DB_DATOS)
    if not destino.exists():
        return None
    try:
        uri = f"file:{destino.resolve().as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error:
        return None


def leer_precios(ruta: Path | str | None = None) -> list[dict]:
    """Devuelve los productos disponibles como lista de dicts.

    Si la tabla no existe o la base no responde, devuelve [].
    """
    conn = _conectar_solo_lectura(ruta)
    if conn is None:
        return []
    try:
        try:
            filas = conn.execute(
                """
                SELECT corte, COALESCE(alias, '') AS alias,
                       precio_bs_kg, disponible
                FROM productos
                WHERE disponible = 1
                ORDER BY corte
                """
            ).fetchall()
        except sqlite3.Error:
            # Tolerancia por si la base real no tiene la columna alias/disponible.
            filas = conn.execute(
                "SELECT corte, '' AS alias, precio_bs_kg, 1 AS disponible "
                "FROM productos ORDER BY corte"
            ).fetchall()
        return [dict(fila) for fila in filas]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def hay_datos(ruta: Path | str | None = None) -> bool:
    """True si hay al menos precios u horarios cargados en la base."""
    return bool(leer_precios(ruta)) or bool(leer_horarios(ruta))


def leer_horarios(ruta: Path | str | None = None) -> dict[str, dict]:
    """Devuelve {dia_semana: {abre, cierra, activo}}."""
    conn = _conectar_solo_lectura(ruta)
    if conn is None:
        return {}
    try:
        filas = conn.execute(
            "SELECT dia_semana, abre, cierra, activo FROM horarios"
        ).fetchall()
        return {fila["dia_semana"]: dict(fila) for fila in filas}
    except sqlite3.Error:
        return {}
    finally:
        conn.close()


def leer_fechas_especiales(ruta: Path | str | None = None) -> list[dict]:
    """Devuelve todas las fechas especiales cargadas."""
    conn = _conectar_solo_lectura(ruta)
    if conn is None:
        return []
    try:
        filas = conn.execute(
            "SELECT fecha, abre, cierra, cerrado, motivo "
            "FROM fechas_especiales ORDER BY fecha"
        ).fetchall()
        return [dict(fila) for fila in filas]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def leer_fecha_especial(
    fecha: date | str, ruta: Path | str | None = None
) -> dict | None:
    """Devuelve la fila de fechas_especiales para esa fecha, si existe."""
    clave = fecha.isoformat() if isinstance(fecha, date) else str(fecha)
    conn = _conectar_solo_lectura(ruta)
    if conn is None:
        return None
    try:
        fila = conn.execute(
            "SELECT fecha, abre, cierra, cerrado, motivo "
            "FROM fechas_especiales WHERE fecha = ?",
            (clave,),
        ).fetchone()
        return dict(fila) if fila else None
    except sqlite3.Error:
        return None
    finally:
        conn.close()


def horario_del_dia(
    fecha: date, ruta: Path | str | None = None
) -> dict | None:
    """Horario especial si existe; si no, el horario semanal activo."""
    especial = leer_fecha_especial(fecha, ruta)
    if especial:
        return {
            "abre": especial.get("abre"),
            "cierra": especial.get("cierra"),
            "cerrado": bool(especial.get("cerrado")),
            "motivo": especial.get("motivo") or "",
            "especial": True,
        }

    dia = DIAS[fecha.weekday()]
    horario = leer_horarios(ruta).get(dia)
    if not horario or not horario.get("activo") or not horario.get("abre"):
        return None
    return {
        "abre": horario["abre"],
        "cierra": horario["cierra"],
        "cerrado": False,
        "motivo": "",
        "especial": False,
    }


def _minutos(hora: str | None) -> int | None:
    if not hora:
        return None
    try:
        partes = hora.split(":")
        return int(partes[0]) * 60 + int(partes[1])
    except (ValueError, IndexError):
        return None


def _hhmm(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def estado_local(
    ahora: datetime | None = None, ruta: Path | str | None = None
) -> str:
    """Estado del local en el momento indicado (hora de Bolivia)."""
    if ahora is None:
        ahora = datetime.now(ZONA_BOLIVIA)
    elif ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=ZONA_BOLIVIA)

    hora_actual = ahora.strftime("%H:%M")
    horario = horario_del_dia(ahora.date(), ruta)

    if horario is None:
        return f"cerrado ahora ({hora_actual}); hoy no atiende"
    if horario["cerrado"]:
        motivo = f" ({horario['motivo']})" if horario["motivo"] else ""
        return f"cerrado ahora ({hora_actual}){motivo}; hoy no atiende"

    apertura = _minutos(horario.get("abre"))
    cierre = _minutos(horario.get("cierra"))
    if apertura is None or cierre is None or cierre <= apertura:
        return f"sin datos de horario válidos (hora actual: {hora_actual})"

    minuto_actual = ahora.hour * 60 + ahora.minute
    if apertura <= minuto_actual < cierre:
        return f"abierto ahora ({hora_actual}); cierra a las {_hhmm(cierre)}"
    if minuto_actual < apertura:
        return f"cerrado ahora ({hora_actual}); abre a las {_hhmm(apertura)}"
    return f"cerrado ahora ({hora_actual}); el horario de hoy ya terminó"


def formatear_datos_negocio(
    ahora: datetime | None = None, ruta: Path | str | None = None
) -> str:
    """Texto compacto con precios y horario para inyectar en el prompt."""
    if ahora is None:
        ahora = datetime.now(ZONA_BOLIVIA)
    elif ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=ZONA_BOLIVIA)

    lineas: list[str] = []

    precios = leer_precios(ruta)
    if precios:
        lineas.append("Precios de referencia (Bs/kg):")
        for producto in precios:
            alias = (
                f" (también {producto['alias']})"
                if producto.get("alias")
                else ""
            )
            lineas.append(
                f"- {producto['corte'].capitalize()}{alias}: "
                f"{float(producto['precio_bs_kg']):.2f}"
            )
    else:
        lineas.append("No hay precios cargados en la base.")

    dia = DIAS[ahora.weekday()]
    horario = horario_del_dia(ahora.date(), ruta)
    if horario is None:
        lineas.append(f"Horario de hoy ({dia}): sin horario cargado.")
    elif horario["cerrado"]:
        motivo = f" ({horario['motivo']})" if horario["motivo"] else ""
        lineas.append(f"Horario de hoy ({dia}): cerrado{motivo}.")
    else:
        lineas.append(
            f"Horario de hoy ({dia}): "
            f"{horario['abre']} a {horario['cierra']}."
        )

    lineas.append(f"Estado ahora: {estado_local(ahora, ruta)}")

    if config.TELEFONO_REPRESENTANTE:
        lineas.append(
            f"Teléfono del representante: {config.TELEFONO_REPRESENTANTE}"
        )

    return "\n".join(lineas)
