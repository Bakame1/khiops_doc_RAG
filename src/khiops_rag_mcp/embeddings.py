"""Génération d'embeddings via SentenceTransformers (exécution locale, 100% hors-ligne après le
premier téléchargement du modèle)."""

import os
import sys
import threading
from typing import TYPE_CHECKING

from khiops_rag_mcp import config

# Bloque les vérifications réseau de huggingface_hub : on reste sur le cache local rempli par build_index.py.
os.environ.setdefault("HF_HUB_OFFLINE", "1")

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

_model: "SentenceTransformer | None" = None
_model_lock = threading.Lock()


def _get_model() -> "SentenceTransformer":
    global _model
    if _model is not None:
        return _model
    with _model_lock:
        # Un autre thread a pu terminer le chargement pendant qu'on attendait le verrou.
        if _model is None:
            # Import différé pour ne pas ralentir le handshake `initialize` du serveur MCP.
            from sentence_transformers import SentenceTransformer

            print(
                "Chargement du modèle d'embeddings (paraphrase-multilingual-MiniLM-L12-v2)...",
                file=sys.stderr,
                flush=True,
            )
            _model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
            print("Modèle d'embeddings chargé, prêt à traiter les requêtes.", file=sys.stderr, flush=True)
    return _model


def preload_model() -> None:
    """Force le chargement du modèle (utilisé pour le précharger en arrière-plan au démarrage)."""
    _get_model()


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Vectorise une liste de textes (utilisé à la fois pour l'ingestion et pour les requêtes)."""
    vectors = _get_model().encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return vectors.tolist()


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
