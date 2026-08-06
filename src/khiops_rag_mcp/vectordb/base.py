"""Abstraction de la base vectorielle (permet de changer de backend sans impacter le reste du code)."""

from abc import ABC, abstractmethod

from khiops_rag_mcp.models import Chunk, SearchResult


class VectorDBProvider(ABC):
    """Interface qu'un backend de base vectorielle doit implémenter."""

    @abstractmethod
    def upsert(self, chunks: list[Chunk]) -> None:
        """Insère ou met à jour une liste de chunks (déjà vectorisés) dans la base."""

    @abstractmethod
    def search(self, query_embedding: list[float], limit: int = 5) -> list[SearchResult]:
        """Retourne les `limit` chunks les plus proches du vecteur de requête."""
