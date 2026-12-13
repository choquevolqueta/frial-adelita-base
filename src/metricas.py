"""Métricas de observabilidad: latencia, tokens, costo y registro JSONL."""

import json
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src import config


@contextmanager
def medir(tiempos: dict[str, float], etapa: str) -> Iterator[None]:
    """Cronometra un bloque y guarda el resultado en ``tiempos[etapa]``."""
    inicio = time.perf_counter()
    try:
        yield
    finally:
        tiempos[etapa] = time.perf_counter() - inicio


def aprox_tokens(texto: str) -> int:
    """Estimación barata: ~4 caracteres por token."""
    return len(texto) // 4


def calcular_costo(
    tokens_entrada: int,
    tokens_salida: int,
    tarifa_entrada_x1M: float | None = None,
    tarifa_salida_x1M: float | None = None,
) -> float:
    """Costo estimado en USD. Las tarifas se leen de config en cada llamada."""
    if tarifa_entrada_x1M is None:
        tarifa_entrada_x1M = config.TARIFA_ENTRADA_X1M
    if tarifa_salida_x1M is None:
        tarifa_salida_x1M = config.TARIFA_SALIDA_X1M

    costo_entrada = (tokens_entrada / 1_000_000) * tarifa_entrada_x1M
    costo_salida = (tokens_salida / 1_000_000) * tarifa_salida_x1M
    return round(costo_entrada + costo_salida, 6)


def resumir_uso(
    usage_metadata: dict | None,
) -> tuple[dict | None, float | None]:
    """Extrae tokens y costo desde ``usage_metadata`` de LangChain."""
    if not usage_metadata:
        return None, None

    tokens = {
        "entrada": int(usage_metadata.get("input_tokens") or 0),
        "salida": int(usage_metadata.get("output_tokens") or 0),
        "total": int(usage_metadata.get("total_tokens") or 0),
    }
    costo = calcular_costo(tokens["entrada"], tokens["salida"])
    return tokens, costo


def guardar_jsonl(
    registro: dict,
    nombre_archivo: str,
    carpeta: Path | str | None = None,
) -> Path:
    """Agrega una línea JSON al archivo indicado y devuelve su ruta."""
    destino = Path(carpeta) if carpeta else config.CARPETA_LOGS
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / nombre_archivo
    with open(ruta, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")
    return ruta
