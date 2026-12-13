"""Funciones puras de apoyo: texto, contexto y citas."""

from typing import Any, Iterable


def extraer_texto(contenido: Any) -> str:
    """Normaliza la respuesta de Gemini, que puede venir como str o como bloques."""
    if contenido is None:
        return ""

    if isinstance(contenido, str):
        return contenido.strip()

    if isinstance(contenido, list):
        partes: list[str] = []
        for bloque in contenido:
            if isinstance(bloque, str):
                partes.append(bloque.strip())
            elif isinstance(bloque, dict) and bloque.get("type", "text") == "text":
                texto = bloque.get("text")
                if texto:
                    partes.append(str(texto).strip())
        return " ".join(parte for parte in partes if parte).strip()

    return str(contenido).strip()


def _partes_documento(documento: Any) -> tuple[str, dict]:
    """Acepta un Document de LangChain o un dict equivalente."""
    if isinstance(documento, dict):
        return str(documento.get("page_content", "")), dict(
            documento.get("metadata") or {}
        )
    return str(documento.page_content), dict(documento.metadata or {})


def formatear_contexto(chunks_recuperados: Iterable[Any]) -> tuple[str, list[dict]]:
    """Arma el contexto numerado y la lista de citas.

    Ejemplo de línea: ``[1] (politica.md) La política permite...``
    """
    lineas: list[str] = []
    citas: list[dict] = []

    for numero, documento in enumerate(chunks_recuperados, start=1):
        texto, metadata = _partes_documento(documento)
        fuente = metadata.get("fuente", "desconocida")
        texto = texto.strip()
        lineas.append(f"[{numero}] ({fuente}) {texto}")
        citas.append(
            {"numero": numero, "fuente": fuente, "fragmento": recortar(texto, 300)}
        )

    return "\n\n".join(lineas), citas


def recortar(texto: str, maximo: int = 200) -> str:
    """Recorta sin superar ``maximo`` caracteres (incluidos los puntos suspensivos)."""
    texto = " ".join(str(texto).split())
    if len(texto) <= maximo:
        return texto
    if maximo <= 3:
        return texto[:maximo]
    return texto[: maximo - 3].rstrip() + "..."


def fuentes_unicas(citas: Iterable[dict]) -> list[str]:
    """Devuelve las fuentes en el orden en que aparecen, sin repetir."""
    vistas: list[str] = []
    for cita in citas:
        fuente = cita.get("fuente", "desconocida")
        if fuente not in vistas:
            vistas.append(fuente)
    return vistas
