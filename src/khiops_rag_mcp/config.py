"""Configuration centralisée du serveur, chargée depuis l'environnement (.env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

# Base vectorielle (Qdrant en mode persistant local, pas de conteneur externe)
QDRANT_STORAGE_PATH = str(PROJECT_ROOT / "storage" / "qdrant_data")
QDRANT_COLLECTION_NAME = "khiops_docs"

# Embeddings : modèle multilingue pour supporter les requêtes FR/EN sur une doc en anglais
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIMENSION = 384

# Recherche hybride (dense + BM25, fusionnés nativement par Qdrant). Fusion : "rrf" ou "dbsf",
# cf. README pour la comparaison.
SPARSE_MODEL_NAME = "Qdrant/bm25"
# fastembed utilise sinon le dossier Temp du système, qui n'est pas persistant.
SPARSE_MODEL_CACHE_DIR = str(PROJECT_ROOT / "storage" / "fastembed_cache")
HYBRID_FUSION = os.getenv("HYBRID_FUSION", "rrf")
# Nombre de candidats remontés par chaque branche (dense, sparse) avant fusion, toujours >= limit.
HYBRID_PREFETCH_LIMIT = 50

# LLM (non utilisé par les outils MCP actuels, réservé aux évolutions futures)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mistral")
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
MISTRAL_MODEL_NAME = os.getenv("MISTRAL_MODEL_NAME", "mistral-small-latest")

# Chunking
CHUNK_MAX_CHARS = 1200
CHUNK_OVERLAP_RATIO = 0.12
