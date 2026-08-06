"""Parsers par type de fichier : extraction du texte brut prêt à être chunké."""

import json
from pathlib import Path

TEXT_EXTENSIONS = {".md", ".rst", ".py"}


def parse_text_file(path: Path) -> str:
    """Lit un fichier texte brut (.md, .rst, .py) tel quel."""
    return path.read_text(encoding="utf-8")


def parse_notebook(path: Path) -> str:
    """Extrait et concatène le contenu des cellules markdown et code d'un notebook .ipynb."""
    notebook = json.loads(path.read_text(encoding="utf-8"))
    parts = []
    for cell in notebook.get("cells", []):
        cell_type = cell.get("cell_type")
        if cell_type not in ("markdown", "code"):
            continue
        source = cell.get("source", "")
        text = "".join(source) if isinstance(source, list) else source
        if not text.strip():
            continue
        parts.append(f"```python\n{text}\n```" if cell_type == "code" else text)
    return "\n\n".join(parts)


def parse_source_file(path: Path) -> str:
    """Dispatch vers le bon parseur selon l'extension du fichier."""
    suffix = path.suffix.lower()
    if suffix == ".ipynb":
        return parse_notebook(path)
    if suffix in TEXT_EXTENSIONS:
        return parse_text_file(path)
    raise ValueError(f"Extension non supportée : {suffix}")
