"""Crea la base dummy de Frial Adelita desde la raíz del proyecto.

Uso:
    python scripts/crear_db_dummy.py
    python scripts/crear_db_dummy.py --reiniciar

Los datos de ejemplo se editan en src/datos_dummy.py.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.datos_dummy import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
