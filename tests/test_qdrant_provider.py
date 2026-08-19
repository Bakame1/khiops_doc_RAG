"""Test d'intégration léger de QdrantProvider (mode persistant local, dossier temporaire).

Couvre en particulier la régression du bug corrigé le 19/08/2026 (cf. specifications.md,
Module 8) : `build_index.py` n'était pas idempotent et accumulait des doublons à chaque
relance faute de vider la collection au préalable.
"""

import uuid
from pathlib import Path

from khiops_rag_mcp.models import Chunk
from khiops_rag_mcp.vectordb.qdrant_provider import QdrantProvider

_DIMENSION = 384


def _make_chunks(n: int) -> list[Chunk]:
    return [
        Chunk(
            id=str(uuid.uuid4()),
            content=f"Khiops train_predictor exemple numero {i}",
            metadata={"source_file": "test.md", "type": "markdown"},
            embedding=[0.01 * i] * _DIMENSION,
        )
        for i in range(n)
    ]


def _make_provider(tmp_path: Path) -> QdrantProvider:
    return QdrantProvider(
        storage_path=str(tmp_path / "qdrant_data"),
        collection_name="test_collection",
        embedding_dimension=_DIMENSION,
    )


def test_reset_collection_evite_l_accumulation_de_doublons(tmp_path: Path):
    provider = _make_provider(tmp_path)
    chunks = _make_chunks(5)

    provider.upsert(chunks)
    provider.reset_collection()
    provider.upsert(chunks)

    points_count = provider._client.get_collection("test_collection").points_count
    assert points_count == len(chunks)


def test_upsert_sans_reset_met_a_jour_les_points_existants(tmp_path: Path):
    # Même IDs réinsérés sans reset : upsert doit remplacer, pas dupliquer.
    provider = _make_provider(tmp_path)
    chunks = _make_chunks(3)

    provider.upsert(chunks)
    provider.upsert(chunks)

    points_count = provider._client.get_collection("test_collection").points_count
    assert points_count == len(chunks)


def test_search_retrouve_le_chunk_le_plus_proche(tmp_path: Path):
    provider = _make_provider(tmp_path)
    chunks = _make_chunks(3)
    provider.upsert(chunks)

    results = provider.search(query_embedding=[0.0] * _DIMENSION, query_text="train_predictor", limit=3)

    assert len(results) == 3
    assert all("train_predictor" in r.content for r in results)
