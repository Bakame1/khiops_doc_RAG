"""Implémentation Qdrant (mode persistant local, sans conteneur externe) de VectorDBProvider."""

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from khiops_rag_mcp import config
from khiops_rag_mcp.models import Chunk, SearchResult
from khiops_rag_mcp.vectordb.base import VectorDBProvider


class QdrantProvider(VectorDBProvider):
    def __init__(
        self,
        storage_path: str = config.QDRANT_STORAGE_PATH,
        collection_name: str = config.QDRANT_COLLECTION_NAME,
        embedding_dimension: int = config.EMBEDDING_DIMENSION,
    ) -> None:
        self._collection_name = collection_name
        self._client = QdrantClient(path=storage_path)
        if not self._client.collection_exists(collection_name):
            self._client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=embedding_dimension, distance=Distance.COSINE),
            )

    def upsert(self, chunks: list[Chunk]) -> None:
        points = [
            PointStruct(
                id=chunk.id,
                vector=chunk.embedding,
                payload={"content": chunk.content, **chunk.metadata},
            )
            for chunk in chunks
        ]
        self._client.upsert(collection_name=self._collection_name, points=points)

    def search(self, query_embedding: list[float], limit: int = 5) -> list[SearchResult]:
        hits = self._client.query_points(
            collection_name=self._collection_name,
            query=query_embedding,
            limit=limit,
        ).points
        results = []
        for hit in hits:
            payload = dict(hit.payload or {})
            content = payload.pop("content", "")
            results.append(SearchResult(content=content, metadata=payload, score=hit.score))
        return results
