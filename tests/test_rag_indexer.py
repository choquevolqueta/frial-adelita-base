import pytest
from langchain_core.documents import Document

from src import rag_indexer
from src.rag_indexer import (
    VectorStoreVacio,
    cargar_documentos,
    cargar_vectorstore,
    crear_splitter,
    generar_ids,
    indexar_corpus,
    main,
    verificar_integridad,
)


def _crear_corpus(tmp_path):
    (tmp_path / "a.md").write_text(
        "# Delivery\n\nPor ahora no hacemos delivery.", encoding="utf-8"
    )
    (tmp_path / "b.txt").write_text(
        "Aceptamos efectivo y QR.", encoding="utf-8"
    )
    (tmp_path / "ignorar.pdf").write_text("no es texto", encoding="utf-8")
    return tmp_path


def test_cargar_documentos_solo_lee_md_y_txt(tmp_path):
    carpeta = _crear_corpus(tmp_path)
    documentos = cargar_documentos(carpeta)

    assert len(documentos) == 2
    fuentes = {documento.metadata["fuente"] for documento in documentos}
    assert fuentes == {"a.md", "b.txt"}
    assert documentos[0].metadata["titulo"] == "Delivery"


def test_generar_ids_es_determinista_y_distingue_fuente():
    chunk = Document(page_content="mismo texto", metadata={"fuente": "a.md"})
    otro = Document(page_content="mismo texto", metadata={"fuente": "b.md"})

    assert generar_ids(chunk) == generar_ids(chunk)
    assert generar_ids(chunk) != generar_ids(otro)
    assert generar_ids(chunk).startswith("a_")


def test_verificar_integridad_falla_con_chunk_vacio():
    with pytest.raises(ValueError):
        verificar_integridad(
            [Document(page_content="   ", metadata={"fuente": "x"})],
            ["texto"],
        )


def test_verificar_integridad_advierte_duplicados(capsys):
    documento = Document(page_content="repetido", metadata={"fuente": "x"})
    verificar_integridad([documento, documento], ["repetido"])
    assert "duplicados" in capsys.readouterr().out


def test_crear_splitter_parte_texto_largo():
    splitter = crear_splitter(chunk_size=50, chunk_overlap=10)
    chunks = splitter.split_text("palabra " * 40)
    assert len(chunks) > 1


def test_indexar_corpus_vacio_falla_antes_de_pedir_embeddings():
    with pytest.raises(ValueError):
        indexar_corpus([])


def test_cargar_vectorstore_inexistente_falla_sin_api_key(tmp_path):
    with pytest.raises(VectorStoreVacio):
        cargar_vectorstore(tmp_path / "no-existe")


def test_main_inspeccionar_sin_indice_devuelve_error(tmp_path, monkeypatch):
    monkeypatch.setattr(rag_indexer.config, "CARPETA_VECTORSTORE", tmp_path / "no-existe")
    assert main(["--inspeccionar"]) == 1


class FakeEmbeddings:
    """Embeddings deterministas de 3 dimensiones, sin llamar a Gemini."""

    def embed_documents(self, textos):
        return [[float(len(texto) % 10), 1.0, 0.5] for texto in textos]

    def embed_query(self, texto):
        return [1.0, 1.0, 0.5]


def test_indexar_y_sincronizar_con_embeddings_falsos(tmp_path, monkeypatch):
    monkeypatch.setattr(rag_indexer, "obtener_embeddings", lambda: FakeEmbeddings())
    destino = tmp_path / "chroma"

    documento = Document(
        page_content="Por ahora no hacemos delivery.", metadata={"fuente": "a.md"}
    )
    vector_store = indexar_corpus([documento], persist_directory=destino)
    ids_iniciales = set(vector_store.get()["ids"])
    assert len(ids_iniciales) == 1

    # Reindexar el mismo corpus no agrega nada.
    vector_store = indexar_corpus([documento], persist_directory=destino)
    assert set(vector_store.get()["ids"]) == ids_iniciales

    # Un documento nuevo agrega un chunk.
    nuevo = Document(
        page_content="Aceptamos efectivo y QR.", metadata={"fuente": "b.md"}
    )
    vector_store = indexar_corpus([documento, nuevo], persist_directory=destino)
    assert len(vector_store.get()["ids"]) == 2

    # Sincronizar elimina lo que ya no está en el corpus.
    vector_store = indexar_corpus(
        [documento], persist_directory=destino, sincronizar=True
    )
    assert set(vector_store.get()["ids"]) == ids_iniciales
