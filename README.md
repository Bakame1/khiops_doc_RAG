# RAG pour documentation Khiops

Serveur MCP de **Retrieval-Augmented Generation** sur la documentation Khiops :
expose au LLM des passages pertinents de la doc (recherche hybride dense + BM25)
plutôt que de le laisser deviner.

## 🚀 Démarrage rapide

```powershell
git clone <url-depot> && cd khiops_doc_RAG
uv sync
# télécharger les modèles (une seule fois, réseau requis)
uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
uv run python -c "from fastembed import SparseTextEmbedding; SparseTextEmbedding(model_name='Qdrant/bm25', cache_dir='storage/fastembed_cache')"
# construire l'index puis lancer le serveur
uv run python scripts/build_index.py
uv run khiops-rag-mcp
```

## 📚 Documentation

Toute la documentation détaillée est dans le **[Wiki](../../wikis/home)** :

| Page | Contenu |
|---|---|
| [Pourquoi un RAG ?](../../wikis/pourquoi-un-rag) | Motivation, principe, limites d'un LLM seul |
| [Pipeline d'indexation](../../wikis/pipeline-indexation) | Crawl → Parse → Chunk → Embed → Upsert Qdrant |
| [Recherche hybride](../../wikis/recherche-hybride) | Dense + BM25, fusion RRF / DBSF |
| [Serveur MCP](../../wikis/serveur-mcp) | Outils `search_khiops_concept` / `read_full_document`, lancement, tests |
| [Évaluation](../../wikis/evaluation) | Recall@k, Precision@k, hit rate, MRR, jeu de 38 requêtes |
| [Périmètre documentaire](../../wikis/perimetre-documentaire) | Ce qui est ingéré, ce qui est exclu |
| [Installation](../../wikis/installation) | Prérequis, dépendances, modèles, variables d'env |

## 📄 Licence

_(à compléter)_
