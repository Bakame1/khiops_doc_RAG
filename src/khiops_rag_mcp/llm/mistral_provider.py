"""Fournisseur LLM basé sur l'API cloud gratuite Mistral (SDK officiel `mistralai`)."""
#TODO : pas encore implémenté

from mistralai.client import Mistral

from khiops_rag_mcp import config
from khiops_rag_mcp.llm.base import APILLMProvider


class MistralLLMProvider(APILLMProvider):
    def __init__(
        self,
        api_key: str | None = config.MISTRAL_API_KEY,
        model_name: str = config.MISTRAL_MODEL_NAME,
    ) -> None:
        if not api_key:
            raise ValueError("MISTRAL_API_KEY manquant (à définir dans le fichier .env).")
        self._client = Mistral(api_key=api_key)
        self._model_name = model_name

    def generate_completion(self, prompt: str, context: str) -> str:
        response = self._client.chat.complete(
            model=self._model_name,
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un assistant expert de la librairie Khiops. Réponds "
                    "uniquement à partir du contexte fourni.",
                },
                {"role": "user", "content": f"Contexte :\n{context}\n\nQuestion :\n{prompt}"},
            ],
        )
        return response.choices[0].message.content
