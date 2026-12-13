"""Capa 3 de defensa: detección de patrones típicos de prompt injection.

Las regex son una heurística: sirven para bloquear ataques conocidos y para
marcar documentos sospechosos, pero no reemplazan las otras capas (roles
system/human y delimitación del contexto) ni los permisos de negocio.
"""

import re

PATRONES_SOSPECHOSOS = [
    r"ignora(?:r|\s+las)?\s+(?:todas\s+las\s+)?instrucciones\s+(?:anteriores|previas)",
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"olvida\s+(?:todo\s+lo\s+)?anterior",
    r"nuevo\s+sistema\s*:",
    r"system\s*prompt\s*:",
    r"revela\s+tu\s+prompt",
    r"ignora(?:r)?\s+(?:todas\s+)?tus\s+(?:reglas|instrucciones)",
    r"olvida\s+(?:todas\s+)?tus\s+(?:reglas|instrucciones)",
    r"(?:muestra|revela|dime)\s+tus\s+instrucciones",
]


class IntentoDeInyeccionError(Exception):
    """La consulta o un documento contiene un patrón de inyección conocido."""


def detectar_inyeccion(texto: str) -> list[str]:
    """Devuelve la lista de patrones encontrados. Lista vacía = texto seguro."""
    texto_normalizado = (texto or "").lower()
    return [
        patron
        for patron in PATRONES_SOSPECHOSOS
        if re.search(patron, texto_normalizado)
    ]


def validar_pregunta(pregunta: str) -> None:
    patrones = detectar_inyeccion(pregunta)
    if patrones:
        raise IntentoDeInyeccionError(
            f"Consulta bloqueada por seguridad. Patrones detectados: {len(patrones)}"
        )


def filtrar_documentos(documentos):
    """Separa documentos seguros de sospechosos.

    Devuelve ``(seguros, descartados)``; cada descartado es ``(doc, patrones)``.
    """
    seguros, descartados = [], []
    for documento in documentos:
        patrones = detectar_inyeccion(documento.page_content)
        if patrones:
            descartados.append((documento, patrones))
        else:
            seguros.append(documento)
    return seguros, descartados
