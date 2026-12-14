from src.rag_indexer import cargar_documentos


def test_corpus_usa_representante_de_ventas_y_no_equipo():
    documentos = cargar_documentos()
    assert documentos
    for documento in documentos:
        contenido = documento.page_content.lower()
        assert "equipo" not in contenido, documento.metadata["fuente"]
