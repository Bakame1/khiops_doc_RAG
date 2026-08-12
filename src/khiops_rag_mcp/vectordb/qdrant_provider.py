"""Implémentation Qdrant (mode persistant local, sans conteneur externe) de VectorDBProvider.

Recherche hybride : un vecteur dense nommé "dense" (sens, via SentenceTransformers) et un vecteur
sparse nommé "bm25" (mots-clés exacts, via le modèle BM25 de `fastembed`, extra officiel Qdrant),
combinés au moment de la recherche par un algorithme de fusion natif à Qdrant (RRF ou DBSF).
"""

from fastembed import SparseTextEmbedding

from qdrant_client import QdrantClient, models

from khiops_rag_mcp import config
from khiops_rag_mcp.models import Chunk, SearchResult
from khiops_rag_mcp.vectordb.base import VectorDBProvider

_DENSE_VECTOR_NAME = "dense"
_SPARSE_VECTOR_NAME = "bm25"


class QdrantProvider(VectorDBProvider):
    def __init__(
        self,
        storage_path: str = config.QDRANT_STORAGE_PATH,
        collection_name: str = config.QDRANT_COLLECTION_NAME,
        embedding_dimension: int = config.EMBEDDING_DIMENSION,
        fusion: str = config.HYBRID_FUSION,
    ) -> None:
        self._collection_name = collection_name
        self._fusion = models.Fusion(fusion)
        self._client = QdrantClient(path=storage_path)
        # Modèle BM25 lexical (léger, pas de torch/GPU requis) : mêmes tokens utilisés à
        # l'ingestion (upsert) et à la recherche (search), pour matcher les mots-clés exacts.
        self._sparse_model = SparseTextEmbedding(model_name=config.SPARSE_MODEL_NAME)

        if not self._client.collection_exists(collection_name):
            self._client.create_collection(
                collection_name=collection_name,
                vectors_config={
                    _DENSE_VECTOR_NAME: models.VectorParams(size=embedding_dimension, distance=models.Distance.COSINE)
                },
                sparse_vectors_config={_SPARSE_VECTOR_NAME: models.SparseVectorParams(modifier=models.Modifier.IDF)},
            )

    def upsert(self, chunks: list[Chunk]) -> None:
        sparse_vectors = list(self._sparse_model.embed([chunk.content for chunk in chunks]))
        points = [
            models.PointStruct(
                id=chunk.id,
                vector={
                    _DENSE_VECTOR_NAME: chunk.embedding,
                    _SPARSE_VECTOR_NAME: models.SparseVector(
                        indices=sparse.indices.tolist(), values=sparse.values.tolist()
                    ),
                },
                payload={"content": chunk.content, **chunk.metadata},
            )
            for chunk, sparse in zip(chunks, sparse_vectors, strict=True)
        ]
        self._client.upsert(collection_name=self._collection_name, points=points)

    def search(self, query_embedding: list[float], query_text: str, limit: int = 5) -> list[SearchResult]:
        sparse_query = next(iter(self._sparse_model.embed([query_text])))
        prefetch_limit = max(config.HYBRID_PREFETCH_LIMIT, limit)

        hits = self._client.query_points(
            collection_name=self._collection_name,
            prefetch=[
                models.Prefetch(query=query_embedding, using=_DENSE_VECTOR_NAME, limit=prefetch_limit),
                models.Prefetch(
                    query=models.SparseVector(indices=sparse_query.indices.tolist(), values=sparse_query.values.tolist()),
                    using=_SPARSE_VECTOR_NAME,
                    limit=prefetch_limit,
                ),
            ],
            query=models.FusionQuery(fusion=self._fusion),
            limit=limit,
        ).points

        results = []
        for hit in hits:
            payload = dict(hit.payload or {})
            content = payload.pop("content", "")
            results.append(SearchResult(content=content, metadata=payload, score=hit.score))
        return results
