"""Tests du serveur : le client MCP en mémoire appelle les vrais outils.

Lancer : .venv/bin/python -m pytest
Chaque test doit pouvoir échouer : casse volontairement une règle de server.py
(par exemple la vérification du dossier) et vérifie qu'un test passe au rouge.
"""

import asyncio
import os
import sys
from pathlib import Path

import pytest

from mcp import Client, StdioServerParameters

DOSSIER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOSSIER))
import server  # noqa: E402


@pytest.fixture(autouse=True)
def projet(tmp_path, monkeypatch):
    """Un faux projet, pour que les tests ne dépendent pas de la machine."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1  # TODO renommer\n# FIXME bug\n", encoding="utf-8")
    (tmp_path / "src" / "b.py").write_text("\n".join(f"# TODO {i}" for i in range(30)), encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "lib.js").write_text("// TODO ignoré", encoding="utf-8")
    (tmp_path / "image.bin").write_bytes(b"\xff\xfe TODO \x00\x81")
    monkeypatch.setattr(server, "RACINE", tmp_path.resolve())
    return tmp_path


def appeler(outil, arguments=None):
    async def _appel():
        async with Client(server.mcp) as client:
            return await client.call_tool(outil, arguments or {})
    return asyncio.run(_appel())


def test_outil_declare_avec_schemas_et_annotations():
    async def _liste():
        async with Client(server.mcp) as client:
            return (await client.list_tools()).tools
    (outil,) = asyncio.run(_liste())
    assert outil.name == "chercher_marqueurs"
    assert outil.description.startswith("Cherche les marqueurs")
    assert outil.annotations.read_only_hint is True
    assert outil.input_schema["properties"]["marqueur"]["enum"] == ["TODO", "FIXME", "HACK", "XXX"]
    # Sans schéma de sortie, Claude reçoit du texte au lieu de données structurées.
    assert outil.output_schema is not None
    assert "marqueurs" in outil.output_schema["properties"]


def test_trouve_les_marqueurs_et_ignore_node_modules_et_binaires():
    r = appeler("chercher_marqueurs", {"marqueur": "FIXME"})
    assert not r.is_error
    assert r.structured_content["marqueurs"] == [{"fichier": "src/a.py", "ligne": 2, "texte": "# FIXME bug"}]


def test_sortie_bornee_avec_conseil():
    r = appeler("chercher_marqueurs", {"limite": 5})
    donnees = r.structured_content
    assert donnees["total"] == 31
    assert donnees["affiches"] == 5
    assert donnees["tronque"] is True
    assert "précise le dossier" in donnees["conseil"]


def test_refuse_de_sortir_du_projet():
    r = appeler("chercher_marqueurs", {"dossier": "../"})
    assert r.is_error
    assert "intérieur du projet" in r.content[0].text


def test_dossier_inconnu_dit_quoi_corriger():
    r = appeler("chercher_marqueurs", {"dossier": "inexistant"})
    assert r.is_error
    assert "Dossier introuvable" in r.content[0].text


def test_entree_hors_schema_refusee():
    r = appeler("chercher_marqueurs", {"marqueur": "NOTE"})
    assert r.is_error
    r = appeler("chercher_marqueurs", {"limite": 1000})
    assert r.is_error


def test_ressource_et_prompt():
    async def _lire():
        async with Client(server.mcp) as client:
            ressource = await client.read_resource("marqueurs://resume")
            prompt = await client.get_prompt("trier_marqueurs", {"marqueur": "FIXME"})
            return ressource, prompt
    ressource, prompt = asyncio.run(_lire())
    assert "- TODO : 31" in ressource.contents[0].text
    assert "chercher_marqueurs" in prompt.messages[0].content.text


def test_demarre_en_stdio_comme_claude_code(projet):
    """Lance le vrai processus, comme Claude Code : vérifie la commande de lancement,
    la lecture de CLAUDE_PROJECT_DIR et l'échange complet par stdio."""
    async def _stdio():
        parametres = StdioServerParameters(
            command=sys.executable,
            args=[str(DOSSIER / "server.py")],
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(projet)},
        )
        async with Client(parametres) as client:
            return await client.call_tool("chercher_marqueurs", {"marqueur": "FIXME"})
    r = asyncio.run(_stdio())
    assert not r.is_error
    assert r.structured_content["total"] == 1
