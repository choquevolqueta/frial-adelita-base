from types import SimpleNamespace

from src.utilidades import (
    extraer_texto,
    formatear_contexto,
    fuentes_unicas,
    recortar,
)


def test_extraer_texto_none_y_string():
    assert extraer_texto(None) == ""
    assert extraer_texto("  hola  ") == "hola"


def test_extraer_texto_bloques_ignora_thinking():
    bloques = [
        {"type": "thinking", "text": "no mostrar"},
        {"type": "text", "text": "uno"},
        {"text": "dos"},
    ]
    assert extraer_texto(bloques) == "uno dos"


def test_formatear_contexto_con_documento():
    documento = SimpleNamespace(
        page_content="La política permite tres maletas.  ",
        metadata={"fuente": "politica.md"},
    )
    contexto, citas = formatear_contexto([documento])

    assert contexto.startswith("[1] (politica.md)")
    assert citas[0]["numero"] == 1
    assert citas[0]["fuente"] == "politica.md"
    assert citas[0]["fragmento"] == "La política permite tres maletas."


def test_formatear_contexto_con_dict_y_metadata_vacia():
    contexto, citas = formatear_contexto(
        [{"page_content": "Destinos: La Paz.", "metadata": {}}]
    )
    assert "(desconocida)" in contexto
    assert citas[0]["fuente"] == "desconocida"


def test_recortar_respeta_el_maximo():
    assert recortar("a" * 10, 5) == "aa..."
    assert len(recortar("a" * 10, 5)) == 5
    assert recortar("corto", 10) == "corto"


def test_fuentes_unicas_conserva_orden():
    citas = [
        {"fuente": "a.md"},
        {"fuente": "b.md"},
        {"fuente": "a.md"},
    ]
    assert fuentes_unicas(citas) == ["a.md", "b.md"]
