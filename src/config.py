"""Configuración central del proyecto.

Todas las rutas y parámetros se pueden sobreescribir con variables de entorno
(ver .env.example). El archivo .env se carga una sola vez al importar.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


class ConfiguracionError(RuntimeError):
    """Se lanza cuando falta una configuración obligatoria."""


RAIZ_PROYECTO: Path = Path(__file__).resolve().parent.parent

load_dotenv(RAIZ_PROYECTO / ".env")


def _ruta(nombre: str, por_defecto: Path) -> Path:
    """Lee una ruta de entorno; las relativas se resuelven contra la raíz."""
    valor = os.getenv(nombre)
    if not valor:
        return por_defecto
    ruta = Path(valor)
    return ruta if ruta.is_absolute() else RAIZ_PROYECTO / ruta


# Carpetas
CARPETA_CORPUS: Path = _ruta("CARPETA_CORPUS", RAIZ_PROYECTO / "docs" / "corpus")
CARPETA_VECTORSTORE: Path = _ruta("CARPETA_VECTORSTORE", RAIZ_PROYECTO / "chroma_db")
CARPETA_LOGS: Path = _ruta("CARPETA_LOGS", RAIZ_PROYECTO / "logs")

# Base de datos de datos exactos (precios y horarios). La dummy se genera con
# scripts/crear_db_dummy.py; para producción se apunta DB_DATOS a la DB real.
DB_DATOS: Path = _ruta("DB_DATOS", RAIZ_PROYECTO / "data" / "frial_adelita.db")

# Representante que recibe los avisos. Es una frase completa para los
# mensajes: "el representante de ventas", "Juan", "la Sra. Ana", etc.
REPRESENTANTE: str = os.getenv("REPRESENTANTE") or "el representante de ventas"
TELEFONO_REPRESENTANTE: str = os.getenv("TELEFONO_REPRESENTANTE", "")

# Modelos de Gemini
MODELO_CHAT: str = os.getenv("MODELO_CHAT", "gemini-3.8-flash")
MODELO_EMBEDDINGS: str = os.getenv(
    "MODELO_EMBEDDINGS", "models/gemini-embedding-001"
)

# Parámetros del RAG
CHUNK_SIZE: int = max(100, int(os.getenv("CHUNK_SIZE", "700")))
CHUNK_OVERLAP: int = max(0, int(os.getenv("CHUNK_OVERLAP", "100")))
if CHUNK_OVERLAP >= CHUNK_SIZE:
    CHUNK_OVERLAP = CHUNK_SIZE - 1
K_POR_DEFECTO: int = max(1, int(os.getenv("K_POR_DEFECTO", "4")))
TIPO_BUSQUEDA: str = os.getenv("TIPO_BUSQUEDA", "similarity")

# Tarifas de referencia (USD por 1M de tokens).
# Gemini 3.8 Flash: 0.75 / 3.75 hasta el 31-dic-2026 y 1.50 / 7.50 desde 2027.
# Se pueden ajustar por .env para que el cálculo de costo siga siendo útil.
TARIFA_ENTRADA_X1M: float = float(os.getenv("TARIFA_ENTRADA_X1M", "0.75"))
TARIFA_SALIDA_X1M: float = float(os.getenv("TARIFA_SALIDA_X1M", "3.75"))


def verificar_api_key() -> None:
    """Falla temprano y con un mensaje claro si no hay clave de Gemini."""
    if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
        raise ConfiguracionError(
            "Falta GOOGLE_API_KEY (o GEMINI_API_KEY) en el archivo .env. "
            "Copiá .env.example a .env y completá tu clave."
        )
