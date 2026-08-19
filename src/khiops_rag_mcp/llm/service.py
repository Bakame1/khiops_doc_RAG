"""Point d'entrée unique pour appeler un LLM, isolé du reste du code (cf. specifications.md)."""
#TODO : pas encore implémenté

from khiops_rag_mcp import config
from khiops_rag_mcp.llm.base import LLMProvider
from khiops_rag_mcp.llm.local_provider import LocalLLMProvider
from khiops_rag_mcp.llm.mistral_provider import MistralLLMProvider

_PROVIDERS: dict[str, type[LLMProvider]] = {
    "mistral": MistralLLMProvider,
    "local": LocalLLMProvider,
}


def ask_to_llm(prompt: str, context: str, provider_name: str = config.LLM_PROVIDER) -> str:
    """Génère une réponse via le fournisseur LLM configuré (mistral par défaut)."""
    provider_cls = _PROVIDERS.get(provider_name)
    if provider_cls is None:
        raise ValueError(f"Fournisseur LLM inconnu : {provider_name!r}")
    provider = provider_cls()
    return provider.generate_completion(prompt, context)
