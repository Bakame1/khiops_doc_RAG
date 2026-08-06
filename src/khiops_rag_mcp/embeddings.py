"""Génération d'embeddings via SentenceTransformers (exécution locale, 100% hors-ligne après le
premier téléchargement du modèle)."""

from sentence_transformers import SentenceTransformer

from khiops_rag_mcp import config

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Vectorise une liste de textes (utilisé à la fois pour l'ingestion et pour les requêtes)."""
    vectors = _get_model().encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return vectors.tolist()


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
