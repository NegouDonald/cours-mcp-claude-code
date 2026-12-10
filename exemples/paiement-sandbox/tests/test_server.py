"""Tests du serveur AangaraaPay (sandbox) contre une FAUSSE API : aucun appel réseau réel."""

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402

appels: list[httpx.Request] = []


def fausse_api(code=200, json=None, entetes=None):
    def repondre(requete):
        appels.append(requete)
        return httpx.Response(code, json=json if json is not None else {}, headers=entetes)
    server.TRANSPORT = httpx.MockTransport(repondre)


@pytest.fixture(autouse=True)
def cle(tmp_path, monkeypatch):
    appels.clear()
    fichier = tmp_path / "cle"
    fichier.write_text("TEST-cle-sandbox", encoding="utf-8")
    monkeypatch.setattr(server, "FICHIER_CLE", fichier)
    yield fichier
    server.TRANSPORT = None


def statut(transaction_id="TXN-TEST-001"):
    async def _appel():
        async with Client(server.mcp) as client:
            return await client.call_tool("statut_paiement", {"transaction_id": transaction_id})
    return asyncio.run(_appel())


def test_lit_le_statut_comme_le_backend():
    fausse_api(json={"data": {"payment_status": "successful", "montant": 5000}})
    r = statut()
    assert not r.is_error
    assert r.structured_content == {"transaction_id": "TXN-TEST-001", "statut": "SUCCESSFUL"}
    requete = appels[0]
    assert requete.method == "POST"
    assert str(requete.url) == "https://api-production.aangaraa-pay.com/sandbox/aangaraa_check_status"
    assert b'"app_key":"TEST-cle-sandbox"' in requete.content.replace(b" ", b"")


def test_status_de_premier_niveau_ignore_s_il_decrit_l_appel():
    """Un "status": "success" de premier niveau décrit l'appel, pas le paiement."""
    fausse_api(json={"status": "success", "data": {}})
    r = statut()
    assert r.is_error and "Aucun statut reconnu" in r.content[0].text


def test_cle_de_production_jamais_envoyee(cle):
    fausse_api()
    cle.write_text("LIVE-vraie-cle", encoding="utf-8")
    r = statut()
    assert r.is_error and "pas une clé sandbox" in r.content[0].text
    assert "LIVE-vraie-cle" not in r.content[0].text
    assert appels == []


def test_adresse_de_production_refusee(monkeypatch):
    fausse_api()
    monkeypatch.setattr(server, "URL_SANDBOX", "https://api-production.aangaraa-pay.com/api/v1")
    r = statut()
    assert r.is_error and "ne vise pas le sandbox" in r.content[0].text
    assert appels == []


def test_redirection_jamais_suivie():
    fausse_api(code=307, entetes={"Location": "https://ailleurs.example.net/"})
    r = statut()
    assert r.is_error and "redirection" in r.content[0].text
    assert len(appels) == 1


def test_identifiant_invalide_refuse_avant_l_appel():
    fausse_api()
    assert statut("TXN 001; DROP").is_error
    assert appels == []


def test_la_description_dit_ce_que_le_sandbox_ne_prouve_pas():
    async def _liste():
        async with Client(server.mcp) as client:
            return (await client.list_tools()).tools
    (outil,) = asyncio.run(_liste())
    assert "toujours SUCCESSFUL" in outil.description
    assert outil.output_schema is not None
