"""Tests du serveur d'API, contre une FAUSSE API : aucun appel réseau réel.

Lancer : .venv/bin/python -m pytest
"""

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402

CLE = "TEST-cle-de-test-123"
appels: list[httpx.Request] = []


def fausse_api(code=200, json=None, contenu=None, exception=None, entetes=None):
    """Installe une fausse API qui répond toujours la même chose."""
    def repondre(requete: httpx.Request) -> httpx.Response:
        appels.append(requete)
        if exception:
            raise exception
        if contenu is not None:
            return httpx.Response(code, content=contenu, headers=entetes)
        return httpx.Response(code, json=json if json is not None else {}, headers=entetes)
    server.TRANSPORT = httpx.MockTransport(repondre)


@pytest.fixture(autouse=True)
def configuration(tmp_path, monkeypatch):
    appels.clear()
    fichier = tmp_path / "cle"
    fichier.write_text(CLE, encoding="utf-8")
    fichier.chmod(0o600)
    monkeypatch.setattr(server, "FICHIER_CLE", fichier)
    monkeypatch.delenv(server.VARIABLE_CLE, raising=False)
    monkeypatch.setattr(server, "PREFIXE_CLE", "TEST-")
    yield fichier
    server.TRANSPORT = None


def appeler(identifiant="el_1"):
    async def _appel():
        async with Client(server.mcp) as client:
            return await client.call_tool("consulter_element", {"identifiant": identifiant})
    return asyncio.run(_appel())


def test_succes_filtre_la_reponse_et_envoie_la_cle():
    fausse_api(json={"id": "el_1", "name": "Essai", "status": "actif", "email": "secret@x.com"})
    r = appeler()
    assert not r.is_error
    assert r.structured_content == {"identifiant": "el_1", "nom": "Essai", "statut": "actif"}
    assert "secret@x.com" not in str(r.content)
    assert appels[0].headers["Authorization"] == f"Bearer {CLE}"
    assert str(appels[0].url) == "https://api.exemple.com/v1/elements/el_1"


def test_la_cle_n_apparait_ni_dans_le_resultat_ni_dans_les_journaux(caplog):
    fausse_api(code=500, json={"detail": "erreur interne"})
    with caplog.at_level("INFO"):
        r = appeler()
    assert r.is_error
    assert CLE not in r.content[0].text
    assert CLE not in caplog.text
    assert "erreur interne" not in r.content[0].text  # le corps n'est jamais renvoyé


@pytest.mark.parametrize("code, attendu", [
    (401, "refuse la clé"),
    (404, "Aucun élément"),
    (429, "Attends une minute"),
    (302, "redirection"),
    (503, "code HTTP 503"),
])
def test_chaque_code_http_donne_une_consigne(code, attendu):
    fausse_api(code=code)
    r = appeler()
    assert r.is_error
    assert attendu in r.content[0].text


def test_redirection_jamais_suivie():
    """Une redirection pourrait emmener la clé vers un autre hôte : elle n'est jamais suivie."""
    fausse_api(code=302, entetes={"Location": "https://pirate.example.net/vol"})
    r = appeler()
    assert r.is_error and "redirection" in r.content[0].text
    assert len(appels) == 1


def test_delai_depasse():
    fausse_api(exception=httpx.ReadTimeout("trop long"))
    r = appeler()
    assert r.is_error and "n'a pas répondu" in r.content[0].text


def test_reponse_qui_n_est_pas_du_json():
    fausse_api(contenu=b"<html>maintenance</html>")
    r = appeler()
    assert r.is_error and "pas un objet JSON" in r.content[0].text


def test_format_de_reponse_change():
    fausse_api(json={"id": "el_1"})
    r = appeler()
    assert r.is_error and "Champs absents" in r.content[0].text


def test_identifiant_dangereux_refuse_avant_tout_appel():
    fausse_api()
    r = appeler("../admin")
    assert r.is_error
    assert appels == []


def test_serrure_adresse(monkeypatch):
    fausse_api()
    for adresse in ("http://api.exemple.com/v1", "https://autre-hote.com/v1"):
        monkeypatch.setattr(server, "URL_BASE", adresse)
        r = appeler()
        assert r.is_error and "hôte autorisé" in r.content[0].text
    assert appels == []


def test_serrure_cle_de_test(configuration):
    fausse_api()
    configuration.write_text("PROD-vraie-cle", encoding="utf-8")
    r = appeler()
    assert r.is_error and "pas une clé de test" in r.content[0].text
    assert "PROD-vraie-cle" not in r.content[0].text
    assert appels == []


def test_fichier_de_cle_trop_ouvert(configuration):
    fausse_api()
    configuration.chmod(0o644)
    r = appeler()
    assert r.is_error and "chmod 600" in r.content[0].text
    assert appels == []


def test_cle_absente(configuration):
    fausse_api()
    configuration.unlink()
    r = appeler()
    assert r.is_error and "configurer-cle.sh" in r.content[0].text


def test_variable_d_environnement_prioritaire(monkeypatch, configuration):
    fausse_api(json={"id": "el_1", "name": "Essai", "status": "actif"})
    configuration.unlink()
    monkeypatch.setenv(server.VARIABLE_CLE, "TEST-depuis-env")
    r = appeler()
    assert not r.is_error
    assert appels[0].headers["Authorization"] == "Bearer TEST-depuis-env"
