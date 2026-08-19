"""Tests du chunking sémantique (sections.py, python_code.py, text_utils.py)."""

from khiops_rag_mcp.chunking.python_code import split_python_sections
from khiops_rag_mcp.chunking.sections import split_markdown_sections, split_rst_sections
from khiops_rag_mcp.chunking.text_utils import split_with_overlap


def test_markdown_sections_respectent_la_hierarchie_de_titres():
    text = "# Titre 1\ntexte a\n\n## Sous-titre\ntexte b\n"
    sections = split_markdown_sections(text)

    assert [s.heading_path for s in sections] == [["Titre 1"], ["Titre 1", "Sous-titre"]]
    assert sections[0].content == "texte a"
    assert sections[1].content == "texte b"


def test_markdown_ignore_les_dieses_dans_un_bloc_de_code():
    text = "# Titre\n\n```python\n# pas un titre\nx = 1\n```\n"
    sections = split_markdown_sections(text)

    assert len(sections) == 1
    assert "# pas un titre" in sections[0].content


def test_rst_exige_une_ligne_vide_avant_le_titre():
    # Un "titre" RST directement dans un bloc code-block (pas de ligne vide avant) doit être ignoré.
    text = "Intro\n\n.. code-block:: python\n    Titre\n    -----\n    x = 1\n"
    sections = split_rst_sections(text)

    assert all(s.title != "Titre" for s in sections)


def test_rst_niveaux_assignes_par_ordre_d_apparition():
    text = "Titre principal\n===============\n\nintro\n\nSous-titre\n----------\n\ndetail\n"
    sections = split_rst_sections(text)

    levels = {s.title: s.level for s in sections if s.title}
    assert levels["Titre principal"] < levels["Sous-titre"]


def test_python_decoupe_par_fonction_et_classe_de_premier_niveau():
    text = "import os\n\ndef foo():\n    return 1\n\n\nclass Bar:\n    def method(self):\n        pass\n"
    sections = split_python_sections(text)

    titles = [s.title for s in sections]
    assert "def foo" in titles
    assert "class Bar" in titles
    # La signature fait partie du contenu du chunk (contexte indispensable).
    assert "def foo" in sections[titles.index("def foo")].content


def test_split_with_overlap_ne_touche_pas_un_texte_court():
    text = "un texte court"
    assert split_with_overlap(text, max_chars=1200) == [text]


def test_split_with_overlap_decoupe_et_chevauche_un_texte_long():
    paragraph = "mot " * 50  # ~200 caractères par paragraphe
    text = "\n\n".join([paragraph] * 10)  # largement > max_chars

    blocks = split_with_overlap(text, max_chars=300, overlap_ratio=0.15)

    assert len(blocks) > 1
    assert all(len(b) <= 300 + 50 for b in blocks)  # tolérance : le chevauchement peut dépasser légèrement
    # Chevauchement réel : la fin d'un bloc doit se retrouver au début du suivant.
    overlap_len = int(300 * 0.15)
    assert blocks[0][-overlap_len:] in blocks[1]


def test_split_with_overlap_texte_vide():
    assert split_with_overlap("   ") == []
