"""Clientes de Gemini (chat y embeddings) con patrón Singleton.

Se crean una sola vez por proceso con @lru_cache. Si falta la API key, la
excepción aparece recién al usar el modelo, no al importar el módulo.
"""

import os
from functools import lru_cache

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings,
)

from src import config


def _preparar_entorno() -> None:
    """langchain-google-genai lee GOOGLE_API_KEY; aceptamos también GEMINI_API_KEY."""
    if not os.getenv("GOOGLE_API_KEY") and os.getenv("GEMINI_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]


@lru_cache(maxsize=1)
def obtener_modelo_chat() -> ChatGoogleGenerativeAI:
    config.verificar_api_key()
    _preparar_entorno()
    return ChatGoogleGenerativeAI(model=config.MODELO_CHAT, temperature=0.2)


@lru_cache(maxsize=1)
def obtener_embeddings() -> GoogleGenerativeAIEmbeddings:
    config.verificar_api_key()
    _preparar_entorno()
    return GoogleGenerativeAIEmbeddings(model=config.MODELO_EMBEDDINGS)
