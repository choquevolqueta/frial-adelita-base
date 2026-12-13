"""Datos de EJEMPLO para la base dummy de Frial Adelita.

Editá las listas PRECIOS, HORARIOS y FECHAS_ESPECIALES y volvé a ejecutar:

    python scripts/crear_db_dummy.py

Los valores iniciales son de ejemplo; reemplazalos por los reales.
La base real se conecta cambiando DB_DATOS en .env.
"""

import argparse
import sqlite3
from pathlib import Path

from src import config

# ---------------------------------------------------------------------------
# DATOS DE EJEMPLO: modificar acá
# ---------------------------------------------------------------------------

PRECIOS = [
    {"corte": "pierna", "alias": "", "precio_bs_kg": 34.0, "disponible": 1},
    {"corte": "brazo", "alias": "paleta", "precio_bs_kg": 34.0, "disponible": 1},
    {"corte": "cadera", "alias": "", "precio_bs_kg": 35.0, "disponible": 1},
    {"corte": "cuello", "alias": "cogote", "precio_bs_kg": 35.0, "disponible": 1},
    {"corte": "espalda", "alias": "chuleta", "precio_bs_kg": 37.0, "disponible": 1},
    {"corte": "costilla", "alias": "", "precio_bs_kg": 45.0, "disponible": 1},
    {"corte": "chorizo", "alias": "", "precio_bs_kg": 50.0, "disponible": 1},
]

HORARIOS = [
    {"dia_semana": "lunes", "abre": None, "cierra": None, "activo": 0},
    {"dia_semana": "martes", "abre": None, "cierra": None, "activo": 0},
    {"dia_semana": "miercoles", "abre": "09:00", "cierra": "16:00", "activo": 1},
    {"dia_semana": "jueves", "abre": "09:00", "cierra": "16:00", "activo": 1},
    {"dia_semana": "viernes", "abre": "09:00", "cierra": "18:00", "activo": 1},
    {"dia_semana": "sabado", "abre": "09:00", "cierra": "18:00", "activo": 1},
    {"dia_semana": "domingo", "abre": "10:00", "cierra": "13:00", "activo": 1},
]

FECHAS_ESPECIALES = [
    {
        "fecha": "2026-12-25",
        "abre": None,
        "cierra": None,
        "cerrado": 1,
        "motivo": "Navidad",
    },
    {
        "fecha": "2026-12-31",
        "abre": "09:00",
        "cierra": "20:00",
        "cerrado": 0,
        "motivo": "Horario especial de fin de año",
    },
]

ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    corte TEXT PRIMARY KEY,
    alias TEXT NOT NULL DEFAULT '',
    precio_bs_kg REAL NOT NULL,
    disponible INTEGER NOT NULL DEFAULT 1,
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS horarios (
    dia_semana TEXT PRIMARY KEY,
    abre TEXT,
    cierra TEXT,
    activo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS fechas_especiales (
    fecha TEXT PRIMARY KEY,
    abre TEXT,
    cierra TEXT,
    cerrado INTEGER NOT NULL DEFAULT 0,
    motivo TEXT NOT NULL DEFAULT ''
);
"""


def crear_db(
    ruta: Path | str | None = None, reiniciar: bool = False
) -> Path:
    """Crea o actualiza la base dummy. Devuelve la ruta del archivo."""
    destino = Path(ruta or config.DB_DATOS)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if reiniciar and destino.exists():
        destino.unlink()

    conn = sqlite3.connect(destino)
    try:
        conn.executescript(ESQUEMA)
        # Reemplazamos el contenido para que los cambios en las listas se vean.
        conn.execute("DELETE FROM productos")
        conn.execute("DELETE FROM horarios")
        conn.execute("DELETE FROM fechas_especiales")

        conn.executemany(
            """
            INSERT INTO productos (corte, alias, precio_bs_kg, disponible)
            VALUES (:corte, :alias, :precio_bs_kg, :disponible)
            """,
            PRECIOS,
        )
        conn.executemany(
            """
            INSERT INTO horarios (dia_semana, abre, cierra, activo)
            VALUES (:dia_semana, :abre, :cierra, :activo)
            """,
            HORARIOS,
        )
        conn.executemany(
            """
            INSERT INTO fechas_especiales (fecha, abre, cierra, cerrado, motivo)
            VALUES (:fecha, :abre, :cierra, :cerrado, :motivo)
            """,
            FECHAS_ESPECIALES,
        )
        conn.commit()
    finally:
        conn.close()
    return destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Crea la base dummy de precios y horarios de Frial Adelita"
    )
    parser.add_argument(
        "--ruta",
        default=str(config.DB_DATOS),
        help="Ruta del archivo SQLite a crear",
    )
    parser.add_argument(
        "--reiniciar",
        action="store_true",
        help="Borra el archivo antes de crearlo",
    )
    opciones = parser.parse_args(argv)

    destino = crear_db(opciones.ruta, reiniciar=opciones.reiniciar)
    print(f"Base dummy creada: {destino}")
    print(f"- Productos: {len(PRECIOS)}")
    print(f"- Horarios semanales: {len(HORARIOS)}")
    print(f"- Fechas especiales: {len(FECHAS_ESPECIALES)}")
    print("Recordá: revisá que los precios y horarios sean los reales en src/datos_dummy.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
