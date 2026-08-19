"""Tests de sécurité de `read_full_document` : `_resolve_safe_path` doit rester confiné à data/
et au périmètre whitelisté du crawler (protection contre le path traversal, cf. specifications.md).
"""

import pytest

from khiops_rag_mcp.mcp_server import _resolve_safe_path

# Fichier réel du périmètre, utilisé comme référence pour les cas valides.
_VALID_PATH = "khiops_docs/actual_doc/setup/pip.md"


def test_accepte_un_chemin_whiteliste_existant():
    resolved = _resolve_safe_path(_VALID_PATH)

    assert resolved.is_file()
    assert resolved.name == "pip.md"


def test_rejette_les_doubles_points():
    with pytest.raises(ValueError):
        _resolve_safe_path("khiops_docs/actual_doc/kdic/../../../../etc/passwd")


def test_rejette_un_chemin_absolu_unix():
    with pytest.raises(ValueError):
        _resolve_safe_path("/etc/passwd")


def test_rejette_un_chemin_avec_lettre_de_lecteur_windows():
    with pytest.raises(ValueError):
        _resolve_safe_path("C:/Windows/System32/drivers/etc/hosts")


def test_rejette_un_fichier_reel_mais_hors_perimetre():
    # papers/ existe potentiellement sur le disque mais est explicitement exclu du périmètre.
    with pytest.raises(ValueError):
        _resolve_safe_path("khiops_docs/actual_doc/papers/BoulleML06.pdf")


def test_fichier_introuvable_leve_une_erreur_dediee():
    with pytest.raises(FileNotFoundError):
        _resolve_safe_path("khiops_docs/actual_doc/setup/ce_fichier_n_existe_pas.md")
