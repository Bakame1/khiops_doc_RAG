"""Découpage sémantique des fichiers .py source par fonctions/classes de premier niveau."""

import re

from khiops_rag_mcp.chunking.sections import Section

_TOP_LEVEL_DEF_RE = re.compile(r"^(def|class)\s+(\w+)")


def split_python_sections(text: str) -> list[Section]:
    lines = text.splitlines()
    starts = []  # (start_idx, title)
    for idx, line in enumerate(lines):
        match = _TOP_LEVEL_DEF_RE.match(line)
        if match:
            starts.append((idx, f"{match.group(1)} {match.group(2)}"))

    sections: list[Section] = []

    preamble_end = starts[0][0] if starts else len(lines)
    preamble = "\n".join(lines[:preamble_end]).strip()
    if preamble:
        sections.append(Section(level=0, title=None, content=preamble, heading_path=[]))

    for i, (start_idx, title) in enumerate(starts):
        end_idx = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        # La ligne `def`/`class` fait partie du contenu (signature = contexte indispensable).
        content = "\n".join(lines[start_idx:end_idx]).strip()
        sections.append(Section(level=1, title=title, content=content, heading_path=[title]))

    return sections
