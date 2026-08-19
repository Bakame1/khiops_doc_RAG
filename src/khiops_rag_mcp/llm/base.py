"""Abstraction du fournisseur LLM (permet de basculer entre API cloud et modèle local)."""
#TODO : pas encore implémenté

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Interface qu'un fournisseur de génération de texte doit implémenter."""

    @abstractmethod
    def generate_completion(self, prompt: str, context: str) -> str:
        """Génère une réponse à partir d'un prompt utilisateur et d'un contexte (chunks retrouvés)."""


class APILLMProvider(LLMProvider):
    """Base commune aux fournisseurs LLM accessibles via une API cloud."""
