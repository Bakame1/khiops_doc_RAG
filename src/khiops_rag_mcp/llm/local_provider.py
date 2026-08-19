"""Fournisseur LLM local (non implémenté). Réservé à une future intégration (ex: Ollama)."""
#TODO : pas encore implémenté

from khiops_rag_mcp.llm.base import LLMProvider


class LocalLLMProvider(LLMProvider):
    def generate_completion(self, prompt: str, context: str) -> str:
        raise NotImplementedError(
            "LocalLLMProvider n'est pas encore implémenté. Utiliser MistralLLMProvider."
        )
