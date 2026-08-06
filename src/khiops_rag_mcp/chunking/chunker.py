"""Dispatch de chunking par type de fichier + construction des Chunks finaux avec métadonnées."""

import uuid
from pathlib import Path

from khiops_rag_mcp.chunking.python_code import split_python_sections
from khiops_rag_mcp.chunking.sections import split_markdown_sections, split_rst_sections
from khiops_rag_mcp.chunking.text_utils import split_with_overlap
from khiops_rag_mcp.ingestion.crawler import SourceFile
from khiops_rag_mcp.models import Chunk

# .ipynb est déjà converti en texte markdown par le parser d'ingestion (headers `#` d'origine).
_SPLITTERS = {
    ".md": split_markdown_sections,
    ".ipynb": split_markdown_sections,
    ".rst": split_rst_sections,
    ".py": split_python_sections,
}

_FILE_TYPES = {".md": "markdown", ".rst": "rst", ".py": "code", ".ipynb": "notebook"}


def build_chunks(source: SourceFile, raw_text: str) -> list[Chunk]:
    """Découpe le texte brut d'un fichier en Chunks sémantiques prêts à être vectorisés."""
    suffix = source.absolute_path.suffix.lower()
    splitter = _SPLITTERS.get(suffix)
    if splitter is None:
        raise ValueError(f"Aucun chunker pour l'extension {suffix}")

    sections = splitter(raw_text)
    file_type = _FILE_TYPES.get(suffix, suffix.lstrip("."))
    chunks: list[Chunk] = []

    for section in sections:
        for piece in split_with_overlap(section.content):
            metadata = {
                "source_file": source.relative_path,
                "type": file_type,
                "h1": section.heading_path[0] if len(section.heading_path) > 0 else None,
                "h2": section.heading_path[1] if len(section.heading_path) > 1 else None,
                "heading_path": section.heading_path,
            }
            chunks.append(Chunk(id=str(uuid.uuid4()), content=piece, metadata=metadata))

    return chunks
