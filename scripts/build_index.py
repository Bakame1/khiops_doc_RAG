"""Script de build : crawl -> parse -> chunk -> embed -> upsert dans Qdrant, en une seule commande.

Usage : python scripts/build_index.py
"""

import time

from khiops_rag_mcp.chunking import build_chunks
from khiops_rag_mcp.embeddings import embed_texts
from khiops_rag_mcp.ingestion import discover_source_files, parse_source_file
from khiops_rag_mcp.models import Chunk
from khiops_rag_mcp.vectordb import QdrantProvider

EMBEDDING_BATCH_SIZE = 64


def _build_all_chunks() -> list[Chunk]:
    chunks: list[Chunk] = []
    file_count = 0
    for source in discover_source_files():
        file_count += 1
        text = parse_source_file(source.absolute_path)
        chunks.extend(build_chunks(source, text))
    print(f"{file_count} fichiers parsés -> {len(chunks)} chunks")
    return chunks


def _embed_chunks(chunks: list[Chunk]) -> None:
    for batch_start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        batch = chunks[batch_start : batch_start + EMBEDDING_BATCH_SIZE]
        vectors = embed_texts([chunk.content for chunk in batch])
        for chunk, vector in zip(batch, vectors, strict=True):
            chunk.embedding = vector
        done = min(batch_start + EMBEDDING_BATCH_SIZE, len(chunks))
        print(f"  embeddings {done}/{len(chunks)}")


def main() -> None:
    start = time.perf_counter()

    chunks = _build_all_chunks()
    if not chunks:
        print("Aucun chunk découvert, vérifier le périmètre d'ingestion.")
        return

    _embed_chunks(chunks)

    provider = QdrantProvider()
    provider.reset_collection()
    provider.upsert(chunks)

    elapsed = time.perf_counter() - start
    print(f"Index construit : {len(chunks)} chunks indexés dans Qdrant ({elapsed:.1f}s)")


if __name__ == "__main__":
    main()
