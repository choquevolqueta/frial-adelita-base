"""Indexador del corpus de Frial Adelita.

Flujo:
  docs/corpus/*.md|*.txt -> chunks -> embeddings de Gemini -> Chroma

Los IDs son deterministas (sha256 de fuente + texto), así que reindexar no
duplica chunks y solo se calculan embeddings de lo nuevo. Con ``--sincronizar``
también se borran de Chroma los chunks que ya no están en el corpus.
"""

import argparse
import hashlib
import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src import config
from src.llm import obtener_embeddings

EXTENSIONES = {".md", ".txt"}


class VectorStoreVacio(Exception):
    """No existe la base vectorial o no tiene chunks."""


def _titulo_markdown(contenido: str) -> str:
    for linea in contenido.splitlines():
        linea = linea.strip()
        if linea.startswith("# "):
            return linea[2:].strip()
    return ""


def cargar_documentos(carpeta: Path | str = config.CARPETA_CORPUS) -> list[Document]:
    """Carga los .md/.txt de una carpeta como Documents de LangChain."""
    carpeta = Path(carpeta)
    if not carpeta.exists():
        raise FileNotFoundError(f"No existe la carpeta del corpus: {carpeta}")

    documentos: list[Document] = []
    for ruta in sorted(carpeta.iterdir()):
        if not ruta.is_file() or ruta.suffix.lower() not in EXTENSIONES:
            continue
        contenido = ruta.read_text(encoding="utf-8")
        if not contenido.strip():
            continue
        documentos.append(
            Document(
                page_content=contenido,
                metadata={
                    "fuente": ruta.name,
                    "titulo": _titulo_markdown(contenido) or ruta.stem,
                },
            )
        )
    return documentos


def crear_splitter(
    chunk_size: int | None = None, chunk_overlap: int | None = None
) -> RecursiveCharacterTextSplitter:
    """Splitter que intenta respetar títulos y párrafos de Markdown."""
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or config.CHUNK_SIZE,
        chunk_overlap=(
            config.CHUNK_OVERLAP if chunk_overlap is None else chunk_overlap
        ),
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
    )


def generar_ids(chunk: Document) -> str:
    """ID estable: mismo texto y misma fuente -> mismo ID."""
    fuente = chunk.metadata.get("fuente", "desconocida")
    texto = f"{fuente}|{chunk.page_content}".encode("utf-8")
    huella = hashlib.sha256(texto).hexdigest()[:16]
    base = Path(fuente).stem.replace(" ", "_")
    return f"{base}_{huella}"


def _textos(originales) -> list[str]:
    return [
        original if isinstance(original, str) else original.page_content
        for original in originales
    ]


def verificar_integridad(chunks: list[Document], corpus_original) -> None:
    """Falla si hay chunks vacíos; advierte si hay duplicados."""
    vacios = [
        indice
        for indice, chunk in enumerate(chunks)
        if not chunk.page_content.strip()
    ]
    if vacios:
        raise ValueError(f"Se detectaron chunks vacíos en los índices: {vacios}")

    textos = [chunk.page_content for chunk in chunks]
    if len(textos) != len(set(textos)):
        print("Advertencia: se detectaron chunks duplicados.")

    total_chunks = sum(len(texto) for texto in textos)
    total_corpus = sum(len(texto) for texto in _textos(corpus_original))
    print(
        f"Integridad | Chunks: {len(chunks)} | "
        f"Caracteres (corpus/chunks): {total_corpus} / {total_chunks}"
    )


def indexar_corpus(
    documentos: list[Document],
    persist_directory: Path | str | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    reiniciar: bool = False,
    sincronizar: bool = False,
) -> Chroma:
    """Divide, embebe e indexa el corpus. Devuelve el vector store abierto."""
    if not documentos:
        raise ValueError("El corpus está vacío: agregá documentos a docs/corpus.")

    destino = Path(persist_directory or config.CARPETA_VECTORSTORE)
    if reiniciar and destino.exists():
        shutil.rmtree(destino)

    splitter = crear_splitter(chunk_size, chunk_overlap)
    chunks = splitter.split_documents(documentos)
    verificar_integridad(chunks, documentos)

    # Si dos chunks tienen el mismo ID, nos quedamos con uno.
    chunks_por_id = {generar_ids(chunk): chunk for chunk in chunks}

    embeddings = obtener_embeddings()
    vector_store = Chroma(
        persist_directory=str(destino), embedding_function=embeddings
    )

    existentes = set(vector_store.get().get("ids") or [])
    ids_nuevos = [id_ for id_ in chunks_por_id if id_ not in existentes]

    if ids_nuevos:
        vector_store.add_documents(
            documents=[chunks_por_id[id_] for id_ in ids_nuevos],
            ids=ids_nuevos,
        )
        print(f"Chunks nuevos indexados: {len(ids_nuevos)}")
    else:
        print("No hay chunks nuevos: no se gastaron tokens de embeddings.")

    if sincronizar:
        ids_obsoletos = sorted(existentes - set(chunks_por_id))
        if ids_obsoletos:
            vector_store.delete(ids=ids_obsoletos)
            print(f"Chunks obsoletos eliminados: {len(ids_obsoletos)}")

    print(f"Chunks totales en Chroma: {len(vector_store.get().get('ids') or [])}")
    return vector_store


def cargar_vectorstore(
    persist_directory: Path | str | None = None,
) -> Chroma:
    """Abre Chroma o falla con un mensaje accionable."""
    destino = Path(persist_directory or config.CARPETA_VECTORSTORE)
    if not destino.exists():
        raise VectorStoreVacio(
            "No existe la base vectorial. Ejecutá primero: "
            "python -m src.rag_indexer"
        )

    embeddings = obtener_embeddings()
    vector_store = Chroma(
        persist_directory=str(destino), embedding_function=embeddings
    )
    if not (vector_store.get().get("ids") or []):
        raise VectorStoreVacio(
            "La base vectorial está vacía. Ejecutá primero: "
            "python -m src.rag_indexer"
        )
    return vector_store


def inspeccionar_chunks(vector_store: Chroma) -> None:
    datos = vector_store.get()
    ids = datos.get("ids") or []
    documentos = datos.get("documents") or []
    metadatas = datos.get("metadatas") or []

    print(f"-- INVENTARIO DE CHUNKS EN CHROMA (Total: {len(ids)}) --")
    for indice, (chunk_id, texto, metadata) in enumerate(
        zip(ids, documentos, metadatas), start=1
    ):
        resumen = (texto or "").replace("\n", " ")[:100]
        print(f"[{indice}] ID: {chunk_id}")
        print(f"    Fuente/Metadata: {metadata}")
        print(f"    Contenido: {resumen}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Indexa el corpus de Frial Adelita en Chroma"
    )
    parser.add_argument(
        "--reiniciar",
        action="store_true",
        help="Borra la base vectorial y reindexa todo desde cero",
    )
    parser.add_argument(
        "--sincronizar",
        action="store_true",
        help="Borra los chunks que ya no están en el corpus",
    )
    parser.add_argument(
        "--inspeccionar",
        action="store_true",
        help="Lista los chunks guardados y no indexa",
    )
    opciones = parser.parse_args(argv)

    try:
        if opciones.inspeccionar:
            inspeccionar_chunks(cargar_vectorstore())
            return 0

        documentos = cargar_documentos()
        print(f"Documentos cargados: {len(documentos)}")
        indexar_corpus(
            documentos,
            reiniciar=opciones.reiniciar,
            sincronizar=opciones.sincronizar,
        )
        return 0
    except (config.ConfiguracionError, VectorStoreVacio, FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
