"""Découverte des fichiers sources à ingérer, selon le périmètre défini dans specifications.md."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from khiops_rag_mcp.config import DATA_DIR

ALLOWED_EXTENSIONS = {".md", ".rst", ".py", ".ipynb"}

# Dossiers whitelistés, parcourus récursivement (relatifs à DATA_DIR)
INCLUDE_DIRS = [
    "khiops_docs/actual_doc/kdic",
    "khiops_docs/actual_doc/learn",
    # "khiops_docs/actual_doc/papers" exclu : PDF, cf. specifications.md.
    "khiops_docs/actual_doc/setup",
    "khiops_docs/actual_doc/tutorials",
    "khiops_docs/actual_doc/ui-docs",
    "python_lib_docs/actual_doc/doc",
    "python_lib_docs/actual_doc/khiops_python_lib_code/samples",
]

# Fichiers isolés whitelistés, à la racine des arbres de doc (relatifs à DATA_DIR)
INCLUDE_FILES = [
    "khiops_docs/actual_doc/contact.md",
    "khiops_docs/actual_doc/legalmatters.md",
    "khiops_docs/actual_doc/references.md",
    "python_lib_docs/actual_doc/README.md",
    "python_lib_docs/actual_doc/CHANGELOG.md",
]


@dataclass(frozen=True)
class SourceFile:
    absolute_path: Path
    # chemin relatif à DATA_DIR, utilisé comme identifiant stable dans les métadonnées des chunks
    relative_path: str


def discover_source_files(data_dir: Path = DATA_DIR) -> Iterator[SourceFile]:
    """Parcourt le périmètre documentaire whitelisté et retourne les fichiers à ingérer."""
    for include_dir in INCLUDE_DIRS:
        root = data_dir / include_dir
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                continue
            if path.name == "__init__.py":
                continue
            yield SourceFile(
                absolute_path=path,
                relative_path=path.relative_to(data_dir).as_posix(),
            )

    for include_file in INCLUDE_FILES:
        path = data_dir / include_file
        if path.is_file():
            yield SourceFile(
                absolute_path=path,
                relative_path=path.relative_to(data_dir).as_posix(),
            )
