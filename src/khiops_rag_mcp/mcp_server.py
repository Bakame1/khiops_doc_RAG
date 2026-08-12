"""Serveur MCP (stdio) exposant la recherche sémantique et la lecture de documents Khiops."""

import sys
import threading
from pathlib import Path

from mcp.server import MCPServer

from khiops_rag_mcp import config
from khiops_rag_mcp.embeddings import embed_text, preload_model
from khiops_rag_mcp.ingestion.crawler import INCLUDE_DIRS, INCLUDE_FILES
from khiops_rag_mcp.vectordb import QdrantProvider

mcp = MCPServer("khiops-rag")

_provider: QdrantProvider | None = None

# Extensions dont le contenu brut n'est pas déjà du Markdown/texte simple.
_CODE_FENCE_LANG = {".py": "python", ".ipynb": "json"}


def _get_provider() -> QdrantProvider:
    global _provider
    if _provider is None:
        _provider = QdrantProvider()
    return _provider


def _is_in_scope(relative_path: str) -> bool:
    """Vérifie que le chemin correspond au périmètre whitelisté du crawler (cf. crawler.py)."""
    if relative_path in INCLUDE_FILES:
        return True
    return any(relative_path == d or relative_path.startswith(d + "/") for d in INCLUDE_DIRS)


def _resolve_safe_path(filepath: str) -> Path:
    """Résout `filepath` (relatif à data/) en chemin absolu, en rejetant toute sortie du périmètre."""
    normalized = filepath.replace("\\", "/").strip()
    if not normalized or normalized.startswith("/") or ":" in normalized or ".." in normalized.split("/"):
        raise ValueError(f"chemin invalide : {filepath!r}")
    if not _is_in_scope(normalized):
        raise ValueError(f"chemin hors périmètre autorisé : {filepath!r}")

    data_dir = config.DATA_DIR.resolve()
    resolved = (data_dir / normalized).resolve()
    if resolved != data_dir and data_dir not in resolved.parents:
        raise ValueError(f"chemin hors périmètre autorisé : {filepath!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"fichier introuvable : {filepath!r}")
    return resolved


@mcp.tool()
def search_khiops_concept(query: str, limit: int = 5) -> str:
    """Recherche sémantique (FR/EN) dans la documentation et les exemples de code Khiops.

    À utiliser en premier pour toute question sur Khiops (concepts théoriques, règles de
    dictionnaire .kdic, API Python, interface graphique). Retourne jusqu'à `limit` chunks
    pertinents, chacun avec son `source_file`, sa hiérarchie de titres et un score de similarité.

    Si les résultats ne conviennent pas, reformule la requête (mots-clés différents, ou essaie
    l'anglais plutôt que le français) plutôt que de répéter une requête quasi identique. Si un
    chunk semble pertinent mais tronqué ou insuffisant pour répondre, utilise `read_full_document`
    avec le `source_file` de ce résultat pour lire le fichier en entier.
    """
    query_embedding = embed_text(query)
    results = _get_provider().search(query_embedding, query_text=query, limit=limit)

    if not results:
        return "Aucun résultat trouvé."

    blocks = []
    for rank, result in enumerate(results, start=1):
        source_file = result.metadata.get("source_file", "?")
        heading_path = result.metadata.get("heading_path") or []
        heading = " > ".join(h for h in heading_path if h) or "(pas de titre)"
        blocks.append(
            f"### [{rank}] {source_file} — {heading} (score: {result.score:.3f})\n\n{result.content}"
        )
    return "\n\n---\n\n".join(blocks)


@mcp.tool()
def read_full_document(filepath: str) -> str:
    """Retourne le contenu intégral d'un fichier source de la documentation Khiops.

    Le paramètre `filepath` doit être la valeur `source_file` renvoyée par un résultat précédent
    de `search_khiops_concept`. Ne jamais deviner ou construire un chemin à la main. À utiliser
    uniquement quand un chunk de `search_khiops_concept` ne fournit pas assez de contexte pour
    répondre correctement (ex: signature de fonction coupée, exemple de code incomplet).
    """
    try:
        resolved = _resolve_safe_path(filepath)
    except (ValueError, FileNotFoundError) as exc:
        return f"Erreur : {exc}"

    content = resolved.read_text(encoding="utf-8")
    lang = _CODE_FENCE_LANG.get(resolved.suffix.lower())
    if lang:
        return f"# {filepath}\n\n```{lang}\n{content}\n```"
    return f"# {filepath}\n\n{content}"


def main() -> None:
    # stdout est réservé au protocole JSON-RPC MCP : tout message diagnostique va sur stderr.
    # reconfigure() force l'UTF-8 quel que soit l'encodage console hérité (évite le mojibake sur
    # les accents quand Windows spawn le process avec un code page différent, ex. cp1252).
    sys.stderr.reconfigure(encoding="utf-8")
    print("Serveur khiops-rag-mcp lancé, Ctrl+C pour l'arrêter.", file=sys.stderr, flush=True)
    # Précharge le modèle d'embeddings en tâche de fond : les tools restent listables tout de
    # suite ; un appel d'outil arrivant avant la fin attend simplement le verrou (pas de double
    # chargement, cf. embeddings._get_model).
    threading.Thread(target=preload_model, daemon=True).start()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
