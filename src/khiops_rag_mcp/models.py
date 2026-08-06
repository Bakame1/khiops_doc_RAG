"""Modèles de données partagés (chunks issus de l'ingestion, résultats de recherche)."""

from dataclasses import dataclass, field


@dataclass
class Chunk:
    """Un fragment de document prêt à être vectorisé et stocké."""

    id: str
    content: str
    metadata: dict = field(default_factory=dict)
    # source_file, h1, h2, type sont attendus dans metadata (cf. specifications.md)
    embedding: list[float] | None = None


@dataclass
class SearchResult:
    """Un résultat de recherche sémantique, avec son score de similarité."""

    content: str
    metadata: dict
    score: float
