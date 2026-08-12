"""Évaluation du retrieval : Recall@k, Precision@k, MRR sur un jeu de requêtes de référence.

Interroge directement QdrantProvider (sans passer par le protocole MCP) pour mesurer la
pertinence de la recherche sémantique utilisée par l'outil `search_khiops_concept`.

Usage : uv run python scripts/evaluate_retrieval.py
"""

import json

from khiops_rag_mcp.config import HYBRID_FUSION, PROJECT_ROOT
from khiops_rag_mcp.embeddings import embed_text
from khiops_rag_mcp.vectordb import QdrantProvider

QUERIES_PATH = PROJECT_ROOT / "evaluation" / "queries.json"
TOP_K = 10  # nombre de chunks récupérés par requête pour le calcul des métriques


def _load_queries() -> list[dict]:
    return json.loads(QUERIES_PATH.read_text(encoding="utf-8"))


def _evaluate_query(provider: QdrantProvider, item: dict) -> dict:
    expected = set(item["expected_source_files"])
    results = provider.search(embed_text(item["query"]), query_text=item["query"], limit=TOP_K)
    retrieved_files = [r.metadata.get("source_file") for r in results]

    hits = [f in expected for f in retrieved_files]
    found_expected = {f for f in retrieved_files if f in expected}
    rank = next((i + 1 for i, hit in enumerate(hits) if hit), None)

    return {
        "id": item["id"],
        "query": item["query"],
        "recall": len(found_expected) / len(expected) if expected else 0.0,
        "precision": sum(hits) / len(hits) if hits else 0.0,
        "reciprocal_rank": 1 / rank if rank else 0.0,
        "rank": rank,
    }


def main() -> None:
    queries = _load_queries()
    provider = QdrantProvider()
    results = [_evaluate_query(provider, item) for item in queries]

    print(f"Fusion : {HYBRID_FUSION}\n")
    print(f"{'ID':<5} {'Rang':<5} {'Recall':<8} {'Precision':<10} Query")
    for r in results:
        print(f"{r['id']:<5} {r['rank'] or '-':<5} {r['recall']:<8.2f} {r['precision']:<10.2f} {r['query'][:70]}")

    n = len(results)
    hit_rate = sum(1 for r in results if r["rank"]) / n

    print(f"\n--- Métriques agrégées (k={TOP_K}, {n} requêtes) ---")
    print(f"Hit rate (>=1 doc attendu dans le top-{TOP_K}) : {hit_rate:.1%}")
    print(f"Recall@{TOP_K} moyen    : {sum(r['recall'] for r in results) / n:.2f}")
    print(f"Precision@{TOP_K} moyen : {sum(r['precision'] for r in results) / n:.2f}")
    print(f"MRR                     : {sum(r['reciprocal_rank'] for r in results) / n:.2f}")

    failures = [r for r in results if r["recall"] == 0.0]
    if failures:
        print(f"\n{len(failures)} requête(s) sans aucun document attendu dans le top-{TOP_K} :")
        for r in failures:
            print(f"  - [{r['id']}] {r['query']}")


if __name__ == "__main__":
    main()
