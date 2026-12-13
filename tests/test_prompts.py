from src.prompts import (
    PROMPT_RAG,
    SIN_INFORMACION,
    SISTEMA_RAG,
    VERSION_PROMPT_RAG,
)


def test_el_prompt_tiene_roles_system_y_human():
    mensajes = PROMPT_RAG.format_messages(
        datos_negocio="Precios: pierna 35.00 Bs/kg.",
        contexto="[1] (delivery.md) No hacemos delivery.",
        pregunta="¿Hacen delivery?",
    )
    assert [mensaje.type for mensaje in mensajes] == ["system", "human"]
    assert "<datos_exactos>" in mensajes[1].content
    assert "<contexto>" in mensajes[1].content
    assert "No hacemos delivery" in mensajes[1].content


def test_el_system_menciona_el_negocio_y_las_reglas():
    assert "Frial Adelita" in SISTEMA_RAG
    assert "dedicada exclusivamente a la carne de cerdo" in SISTEMA_RAG
    assert "No vende pollo, res, cordero" in SISTEMA_RAG
    assert "SOLO con la información" in SISTEMA_RAG
    assert "Nunca inventes precios" in SISTEMA_RAG
    assert "<datos_exactos>" in SISTEMA_RAG


def test_hay_respuesta_fija_y_version():
    assert SIN_INFORMACION
    assert VERSION_PROMPT_RAG == "frial_rag_v4"
