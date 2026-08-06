"""Découpage sémantique par titres pour le Markdown et le reStructuredText."""

import re
from dataclasses import dataclass

_MARKDOWN_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
_RST_ADORNMENT_CHARS = set("=-~^\"'`:.*+#_")


@dataclass
class Section:
    """Un bloc de contenu rattaché à un titre (et à sa hiérarchie de titres parents)."""

    level: int
    title: str | None
    content: str
    heading_path: list[str]


def split_markdown_sections(text: str) -> list[Section]:
    lines = text.splitlines()
    headings = []  # (start_idx, end_idx, level, title), bornes incluses
    in_code_fence = False
    for idx, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue
        match = _MARKDOWN_HEADING_RE.match(line)
        if match:
            headings.append((idx, idx, len(match.group(1)), match.group(2).strip()))
    return _sections_from_headings(lines, headings)


def split_rst_sections(text: str) -> list[Section]:
    lines = text.splitlines()
    headings = []  # (start_idx, end_idx, level, title)
    char_to_level: dict[str, int] = {}

    i = 0
    n = len(lines)
    while i + 1 < n:
        title_text = lines[i].strip()
        underline_char = _adornment_char(lines[i + 1])
        valid_title = title_text and any(ch.isalnum() for ch in title_text)
        if not valid_title or not underline_char or len(lines[i + 1].strip()) < len(title_text):
            i += 1
            continue

        start_idx = i
        has_overline = i > 0 and _adornment_char(lines[i - 1]) == underline_char
        if has_overline:
            start_idx = i - 1

        # Convention RST : un titre est précédé d'une ligne vide (ou du tout début du fichier).
        if start_idx > 0 and lines[start_idx - 1].strip() != "":
            i += 1
            continue

        level = char_to_level.get(underline_char)
        if has_overline:
            level = 1
            char_to_level.setdefault(underline_char, 1)
        elif level is None:
            level = len(char_to_level) + 1
            char_to_level[underline_char] = level

        end_idx = i + 1
        headings.append((start_idx, end_idx, level, title_text))
        i = end_idx + 1

    return _sections_from_headings(lines, headings)


def _adornment_char(line: str) -> str | None:
    stripped = line.strip()
    if len(stripped) < 3:
        return None
    char = stripped[0]
    if char in _RST_ADORNMENT_CHARS and all(c == char for c in stripped):
        return char
    return None


def _sections_from_headings(
    lines: list[str], headings: list[tuple[int, int, int, str]]
) -> list[Section]:
    sections: list[Section] = []

    preamble_end = headings[0][0] if headings else len(lines)
    preamble = "\n".join(lines[:preamble_end]).strip()
    if preamble:
        sections.append(Section(level=0, title=None, content=preamble, heading_path=[]))

    stack: list[tuple[int, str]] = []
    for i, (_start_idx, end_idx, level, title) in enumerate(headings):
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, title))

        content_start = end_idx + 1
        content_end = headings[i + 1][0] if i + 1 < len(headings) else len(lines)
        content = "\n".join(lines[content_start:content_end]).strip()

        sections.append(
            Section(
                level=level,
                title=title,
                content=content,
                heading_path=[t for _, t in stack],
            )
        )

    return sections
