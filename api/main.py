"""API FastAPI del asistente RAG de Frial Adelita."""

import logging
import os
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import errores
from api.esquemas import Consulta, Respuesta
from src import config
from src.rag_cadena import ServicioRAG, obtener_servicio_rag

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Frial Adelita - Asistente RAG",
    version="1.0.0",
    description="Consultas sobre productos, políticas y atención del local.",
)

origenes = [
    origen.strip()
    for origen in os.getenv(
        "ORIGENES_PERMITIDOS",
        "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origen.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

errores.registrar(app)


@app.get("/", tags=["sistema"], summary="Bienvenida")
def bienvenida() -> dict:
    return {
        "respuesta": "¡Bienvenido a la API de Frial Adelita! "
        "Revisá /docs para ver los endpoints."
    }


@app.get("/salud", tags=["sistema"], summary="Verifica que la API responda")
def salud() -> dict:
    return {
        "estado": "OK",
        "modelo_chat": config.MODELO_CHAT,
        "modelo_embedding": config.MODELO_EMBEDDINGS,
    }


def obtener_rag() -> ServicioRAG:
    return obtener_servicio_rag()


@app.post(
    "/consulta",
    tags=["consultas"],
    summary="Pregunta sobre Frial Adelita (RAG)",
    response_model=Respuesta,
)
def consulta(
    datos: Consulta,
    rag: Annotated[ServicioRAG, Depends(obtener_rag)],
):
    return rag.consultar(datos.pregunta, k=datos.k)
