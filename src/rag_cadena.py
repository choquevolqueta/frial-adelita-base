"""Cadena RAG de Frial Adelita.

Flujo de una consulta:
  Etapa 0: seguridad (validar la pregunta)
  Etapa 1: búsqueda vectorial en Chroma
  Etapa 2: filtrar documentos, armar contexto y prompt
  Etapa 3: generar la respuesta con Gemini
  Luego: métricas, citas y registro JSONL
"""

import argparse
import json
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough

from src import config, datos
from src.llm import obtener_modelo_chat
from src.metricas import guardar_jsonl, medir, resumir_uso
from src.prevencion_prompt_inyection import (
    IntentoDeInyeccionError,
    detectar_inyeccion,
    filtrar_documentos,
    validar_pregunta,
)
from src.prompts import PROMPT_RAG, SIN_INFORMACION, VERSION_PROMPT_RAG
from src.rag_indexer import VectorStoreVacio, cargar_vectorstore
from src.utilidades import extraer_texto, formatear_contexto, fuentes_unicas


class ServicioRAG:
    """Orquesta seguridad, recuperación, generación, citas y métricas."""

    def __init__(
        self,
        vector_store: Any,
        modelo: Any,
        k: int | None = None,
        tipo_busqueda: str | None = None,
        registrar: bool = True,
    ) -> None:
        self.vector_store = vector_store
        self.modelo = modelo
        self.k = k or config.K_POR_DEFECTO
        self.tipo_busqueda = tipo_busqueda or config.TIPO_BUSQUEDA
        self.registrar = registrar

    def consultar(self, pregunta: str, k: int | None = None) -> dict:
        k = k or self.k
        tiempos: dict[str, float] = {}

        # Etapa 0: seguridad
        try:
            with medir(tiempos, "seguridad"):
                validar_pregunta(pregunta)
        except IntentoDeInyeccionError as error:
            if self.registrar:
                self._guardar_registro_bloqueado(
                    pregunta,
                    k,
                    str(error),
                    len(detectar_inyeccion(pregunta)),
                )
            raise

        # Etapa 1: búsqueda vectorial
        with medir(tiempos, "busqueda"):
            retriever = self.vector_store.as_retriever(
                search_type=self.tipo_busqueda,
                search_kwargs={"k": k},
            )
            documentos = retriever.invoke(pregunta)

        # Etapa 2: datos exactos + seguridad de documentos + armado del prompt
        with medir(tiempos, "datos"):
            datos_negocio = datos.formatear_datos_negocio()
            hay_datos_exactos = datos.hay_datos()

        with medir(tiempos, "armado_prompt"):
            documentos, descartados = filtrar_documentos(documentos)
            contexto, citas = formatear_contexto(documentos)
            mensajes = PROMPT_RAG.invoke(
                {
                    "datos_negocio": datos_negocio,
                    "contexto": contexto,
                    "pregunta": pregunta,
                }
            )

        # Etapa 3: generación (si hay contexto documental o datos exactos)
        mensaje_ia = None
        with medir(tiempos, "generacion"):
            if documentos or hay_datos_exactos:
                mensaje_ia = self.modelo.invoke(mensajes)

        respuesta = (
            extraer_texto(getattr(mensaje_ia, "content", mensaje_ia))
            if mensaje_ia
            else ""
        )
        if not respuesta:
            respuesta = SIN_INFORMACION

        tokens, costo = resumir_uso(
            getattr(mensaje_ia, "usage_metadata", None)
        )

        resultado = {
            "respuesta": respuesta,
            "fuentes": fuentes_unicas(citas),
            "citas": citas,
            "metricas": {
                "tiempo_ms": {
                    etapa: round(segundos * 1000, 2)
                    for etapa, segundos in tiempos.items()
                },
                "tiempo_total_ms": round(sum(tiempos.values()) * 1000, 2),
                "tokens": tokens,
                "costo_estimado_usd": costo,
                "k": k,
                "chunks_descartados": len(descartados),
                "version_prompt": VERSION_PROMPT_RAG,
            },
        }

        if self.registrar:
            self._guardar_registro(pregunta, resultado)
        return resultado

    @staticmethod
    def _guardar_registro(pregunta: str, resultado: dict) -> None:
        registro = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pregunta": pregunta,
            "respuesta": resultado["respuesta"],
            "fuentes": resultado["fuentes"],
            **resultado["metricas"],
        }
        try:
            guardar_jsonl(registro, "registro_rag.jsonl")
        except OSError as error:
            print(f"No se pudo guardar el registro RAG: {error}")

    @staticmethod
    def _guardar_registro_bloqueado(
        pregunta: str, k: int, motivo: str, patrones_detectados: int
    ) -> None:
        """Guarda intentos bloqueados aparte para poder revisarlos a mano."""
        registro = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "evento": "inyeccion_bloqueada",
            "pregunta": pregunta,
            "motivo": motivo,
            "patrones_detectados": patrones_detectados,
            "k": k,
            "version_prompt": VERSION_PROMPT_RAG,
        }
        try:
            guardar_jsonl(registro, "seguridad_inyecciones.jsonl")
        except OSError as error:
            print(f"No se pudo guardar el registro de seguridad: {error}")

    def invoke(self, pregunta: str, k: int | None = None) -> tuple[str, list[str]]:
        """Atajo compatible con la interfaz de un Runnable: (respuesta, fuentes)."""
        resultado = self.consultar(pregunta, k=k)
        return resultado["respuesta"], resultado["fuentes"]


@lru_cache(maxsize=1)
def obtener_servicio_rag() -> ServicioRAG:
    """Singleton del servicio para no abrir Chroma ni el modelo en cada request."""
    return ServicioRAG(
        vector_store=cargar_vectorstore(),
        modelo=obtener_modelo_chat(),
    )


def construir_cadena_lcel(retriever: Runnable, modelo: Any) -> Runnable:
    """Versión LCEL (operador |) para comparar.

    Ojo: esta variante NO aplica las capas de seguridad ni registra métricas;
    la ruta recomendada para producción es ``ServicioRAG.consultar``.
    """
    solo_contexto = RunnableLambda(lambda docs: formatear_contexto(docs)[0])
    datos_negocio = RunnableLambda(lambda _: datos.formatear_datos_negocio())
    return (
        {
            "contexto": retriever | solo_contexto,
            "pregunta": RunnablePassthrough(),
            "datos_negocio": datos_negocio,
        }
        | PROMPT_RAG
        | modelo
        | StrOutputParser()
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hazle una pregunta al RAG de Frial Adelita"
    )
    parser.add_argument(
        "pregunta",
        help='Pregunta en lenguaje natural, entre comillas: "¿Hacen delivery?"',
    )
    parser.add_argument(
        "--lcel",
        action="store_true",
        help="Usa la variante LCEL (sin seguridad ni métricas)",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=config.K_POR_DEFECTO,
        help="Cantidad de chunks a recuperar",
    )
    parser.add_argument(
        "--sin-registro",
        action="store_true",
        help="No escribe en logs/registro_rag.jsonl",
    )
    opciones = parser.parse_args(argv)

    try:
        servicio = obtener_servicio_rag()
        servicio.registrar = not opciones.sin_registro

        if opciones.lcel:
            retriever = servicio.vector_store.as_retriever(
                search_type=servicio.tipo_busqueda,
                search_kwargs={"k": opciones.k},
            )
            cadena = construir_cadena_lcel(retriever, servicio.modelo)
            print(cadena.invoke(opciones.pregunta))
            return 0

        resultado = servicio.consultar(opciones.pregunta, k=opciones.k)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0
    except IntentoDeInyeccionError as error:
        print(f"[BLOQUEADO] {error}")
        return 1
    except (config.ConfiguracionError, VectorStoreVacio) as error:
        print(f"[ERROR] {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
