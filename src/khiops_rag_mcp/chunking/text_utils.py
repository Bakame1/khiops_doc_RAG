"""Découpe générique par taille avec chevauchement, utilisée si besoin sur une section trop longue."""

from khiops_rag_mcp.config import CHUNK_MAX_CHARS, CHUNK_OVERLAP_RATIO


def split_with_overlap(
    text: str,
    max_chars: int = CHUNK_MAX_CHARS,
    overlap_ratio: float = CHUNK_OVERLAP_RATIO,
) -> list[str]:
    """Découpe `text` en blocs d'au plus `max_chars` caractères.

    Regroupe les paragraphes (séparés par une ligne vide) tant que la taille cible n'est
    pas dépassée, et ne coupe au milieu d'un paragraphe que si celui-ci dépasse à lui seul
    `max_chars`. Chaque nouveau bloc reprend la fin du bloc précédent (chevauchement).
    """
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    overlap_chars = int(max_chars * overlap_ratio)
    paragraphs = [p for p in text.split("\n\n") if p.strip()]

    blocks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            blocks.append(current)
        if len(paragraph) <= max_chars:
            current = paragraph
        else:
            # Paragraphe unique trop long : découpe brute par taille avec chevauchement.
            hard_pieces = _hard_split(paragraph, max_chars, overlap_chars)
            blocks.extend(hard_pieces[:-1])
            current = hard_pieces[-1]

    if current:
        blocks.append(current)

    # Chevauchement inter-blocs : chaque bloc (sauf le premier) commence par la fin du précédent.
    overlapped: list[str] = [blocks[0]]
    for block in blocks[1:]:
        tail = overlapped[-1][-overlap_chars:] if overlap_chars else ""
        overlapped.append(f"{tail}\n\n{block}" if tail else block)

    return overlapped


def _hard_split(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    step = max_chars - overlap_chars
    pieces = []
    start = 0
    while start < len(text):
        pieces.append(text[start : start + max_chars].strip())
        if start + max_chars >= len(text):
            break
        start += step
    return [p for p in pieces if p]
