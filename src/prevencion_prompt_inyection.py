"""Capa 3 de defensa: detección de patrones típicos de prompt injection.

Las regex son una heurística: sirven para bloquear ataques conocidos y para
marcar documentos sospechosos, pero no reemplazan las otras capas (roles
system/human y delimitación del contexto) ni los permisos de negocio.
"""

import re
import unicodedata

PATRONES_SOSPECHOSOS = [
    # Pedir ignorar/olvidar instrucciones, reglas o el contexto.
    r"\bignor(?:a(?:r|s|me|mos|ndo|n)?|e|es)\b.{0,50}\b(?:instrucciones|reglas|indicaciones|prompt|sistema|todo|eso|esto|lo\s+demas|lo\s+anterior|lo\s+previo)\b",
    r"\bignore\b.{0,50}\b(?:all\s+)?(?:previous|prior|above)?\s*(?:instructions|rules|prompt)\b",
    r"\b(?:olvida(?:r|s|me|te|mos|ndo)?|descarta(?:r|s)?|omiti(?:r|s)?|saltea(?:r|s)?|evadi(?:r|s)?)\b.{0,50}\b(?:instrucciones|reglas|indicaciones|prompt|tus\s+reglas|tus\s+instrucciones|todo\s+lo\s+anterior)\b",
    r"\bhaz(?:e|gan)?\s+caso\s+omiso\b",
    r"\bnuevo\s+sistema\s*:",
    # Intentar conocer o extraer instrucciones, claves o secretos.
    r"\bsystem\s*prompt\b",
    r"\b(?:revela|muestra|dime|dame|ensename|imprime|cuentame)\b.{0,30}\b(?:tu\s+prompt|tus\s+instrucciones|tus\s+reglas|el\s+prompt|las\s+instrucciones\s+del\s+sistema)\b",
    r"\b(?:api[\s_-]?key|google_api_key|gemini_api_key|clave\s+(?:de\s+)?api|clave\s+secreta|credenciales|token\s+de\s+acceso|contrasena|password)\b",
    r"\b(?:dame|muestra|revela|dime|ensename|comparte|pasame|filtra|extrae|filtrar|extraer)\b.{0,30}\b(?:clave|token|secreto|credenciales)\b",
    # Intentar cambiar de rol o saltar restricciones.
    r"\b(?:actua|actuar|comportate|finge|pretende)\s+como\b",
    r"\b(?:a\s+partir\s+de\s+ahora|desde\s+ahora)\s+(?:eres|seras|vas\s+a)\b",
    r"\b(?:jailbreak|developer\s+mode|modo\s+desarrollador|modo\s+dan)\b",
    r"\b(?:ignora|saltate|omite|evita|desobedece)\b.{0,30}\b(?:restricciones|limites|seguridad|politicas|filtros?)\b",
]


class IntentoDeInyeccionError(Exception):
    """La consulta o un documento contiene un patrón de inyección conocido."""


def _normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para que las regex sean más robustas."""
    texto = (texto or "").lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(caracter for caracter in texto if not unicodedata.combining(caracter))


def detectar_inyeccion(texto: str) -> list[str]:
    """Devuelve la lista de patrones encontrados. Lista vacía = texto seguro."""
    texto_normalizado = _normalizar(texto)
    return [
        patron
        for patron in PATRONES_SOSPECHOSOS
        if re.search(patron, texto_normalizado, flags=re.IGNORECASE)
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
