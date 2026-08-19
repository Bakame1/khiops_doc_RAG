"""Tests du crawler : respect du périmètre whitelisté (crawler.py)."""

from pathlib import Path

from khiops_rag_mcp.ingestion.crawler import discover_source_files


def _touch(path: Path, content: str = "contenu") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_ne_garde_que_les_dossiers_et_extensions_whitelistes(tmp_path: Path):
    # Fichier dans un dossier whitelisté, extension autorisée : doit être trouvé.
    _touch(tmp_path / "khiops_docs/actual_doc/kdic/table-rules.md")
    # Dossier explicitement hors périmètre (cf. specifications.md) : ne doit jamais apparaître.
    _touch(tmp_path / "khiops_docs/actual_doc/papers/some_paper.md")
    # Extension non whitelistée dans un dossier autorisé : ignorée.
    _touch(tmp_path / "khiops_docs/actual_doc/kdic/notes.txt")
    # __init__.py : toujours exclu, même dans un dossier whitelisté.
    _touch(tmp_path / "python_lib_docs/actual_doc/khiops_python_lib_code/samples/__init__.py")
    _touch(tmp_path / "python_lib_docs/actual_doc/khiops_python_lib_code/samples/samples.py")

    found = {s.relative_path for s in discover_source_files(data_dir=tmp_path)}

    assert "khiops_docs/actual_doc/kdic/table-rules.md" in found
    assert "python_lib_docs/actual_doc/khiops_python_lib_code/samples/samples.py" in found
    assert not any("papers" in p for p in found)
    assert not any(p.endswith(".txt") for p in found)
    assert not any(p.endswith("__init__.py") for p in found)


def test_inclut_les_fichiers_isoles_whitelistes(tmp_path: Path):
    _touch(tmp_path / "khiops_docs/actual_doc/contact.md")

    found = {s.relative_path for s in discover_source_files(data_dir=tmp_path)}

    assert "khiops_docs/actual_doc/contact.md" in found


def test_dossier_absent_ne_fait_pas_echouer_la_decouverte(tmp_path: Path):
    # Aucun des dossiers whitelistés n'existe dans tmp_path : doit renvoyer une liste vide, pas planter.
    assert list(discover_source_files(data_dir=tmp_path)) == []
