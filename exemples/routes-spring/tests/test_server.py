"""Tests de routes-spring sur un faux backend Spring, construit dans un dossier temporaire.

Chaque cas reprend un bug réellement trouvé sur Olia-Learn :
- un chemin de tableau avec {id} cassait l'expression régulière ;
- « Map.class » dans une méthode était pris pour une déclaration de classe ;
- le numéro de ligne pointait vers le début du bloc d'annotations (Swagger), pas vers le mapping.
"""

import asyncio
import sys
from pathlib import Path

import pytest

from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402

APPLICATION = """package com.exemple.app;
@SpringBootApplication
public class Application {}
"""

QUIZ = """package com.exemple.app.quizs;

@RestController
@RequestMapping("/api/quiz")
@PreAuthorize("hasRole('TEACHER')")
public class QuizController {

    @GetMapping({"/{id}", "/detail/{id}"})
    public Quiz lire(@PathVariable Long id) {
        Object o = mapper.convertValue(x, Map.class);
        return null;
    }

    @Operation(
        summary = "Soumettre",
        description = "Soumet les réponses"
    )
    @PostMapping("/{id}/submit")
    @PreAuthorize("hasAnyRole('STUDENT', 'TEACHER')")
    public void soumettre() {}

    @DeleteMapping("/{id}")
    public void supprimer() {}
}
"""

PAIEMENT = """package com.exemple.app.payments;

@RestController
@RequestMapping(value = "/api/payments")
public class PaymentController {
    @RequestMapping(value = "/webhook", method = {RequestMethod.GET, RequestMethod.POST})
    public void webhook() {}

    @DeleteMapping(path = "/{id}")
    @Secured("ROLE_ADMIN")
    public void supprimer() {}
}
"""


@pytest.fixture(autouse=True)
def projet(tmp_path, monkeypatch):
    base = tmp_path / "backend" / "src" / "main" / "java" / "com" / "exemple" / "app"
    (base / "quizs").mkdir(parents=True)
    (base / "payments").mkdir()
    (base / "Application.java").write_text(APPLICATION, encoding="utf-8")
    (base / "quizs" / "QuizController.java").write_text(QUIZ, encoding="utf-8")
    (base / "payments" / "PaymentController.java").write_text(PAIEMENT, encoding="utf-8")
    monkeypatch.setattr(server, "RACINE", tmp_path.resolve())
    monkeypatch.delenv("SPRING_SOURCES", raising=False)
    return tmp_path


def appeler(**arguments):
    async def _appel():
        async with Client(server.mcp) as client:
            return await client.call_tool("routes", arguments)
    return asyncio.run(_appel())


def cles(resultat):
    return {(r["methode"], r["chemin"], r["protection"], r["fichier"]) for r in resultat.structured_content["routes"]}


def test_toutes_les_routes_avec_protection_et_ligne_exacte():
    r = appeler()
    assert not r.is_error
    assert cles(r) == {
        ("GET", "/api/quiz/{id}", "@PreAuthorize(\"hasRole('TEACHER')\")", "quizs/QuizController.java:8"),
        ("GET", "/api/quiz/detail/{id}", "@PreAuthorize(\"hasRole('TEACHER')\")", "quizs/QuizController.java:8"),
        ("POST", "/api/quiz/{id}/submit", "@PreAuthorize(\"hasAnyRole('STUDENT', 'TEACHER')\")",
         "quizs/QuizController.java:18"),
        # Protégée par l'annotation de la classe, même après « Map.class » plus haut.
        ("DELETE", "/api/quiz/{id}", "@PreAuthorize(\"hasRole('TEACHER')\")", "quizs/QuizController.java:22"),
        ("GET", "/api/payments/webhook", "aucune", "payments/PaymentController.java:6"),
        ("POST", "/api/payments/webhook", "aucune", "payments/PaymentController.java:6"),
        ("DELETE", "/api/payments/{id}", "@Secured(\"ROLE_ADMIN\")", "payments/PaymentController.java:9"),
    }
    assert "SecurityConfig" in r.structured_content["attention"]


def test_filtre_module_et_sans_protection():
    r = appeler(module="payments", sans_protection=True)
    assert {(x["methode"], x["chemin"]) for x in r.structured_content["routes"]} == {
        ("GET", "/api/payments/webhook"), ("POST", "/api/payments/webhook")}


def test_module_inconnu_liste_les_modules():
    r = appeler(module="cours")
    assert r.is_error
    assert "Modules existants : payments, quizs" in r.content[0].text


def test_module_avec_chemin_refuse():
    assert appeler(module="../secret").is_error


def test_sortie_bornee(monkeypatch):
    monkeypatch.setattr(server, "MAX_ROUTES", 2)
    donnees = appeler().structured_content
    assert donnees["total"] == 7 and donnees["affichees"] == 2 and donnees["tronque"] is True
    assert "précise un module" in donnees["conseil"]


def test_spring_sources_explicite(monkeypatch):
    monkeypatch.setenv("SPRING_SOURCES", "backend/src/main/java/com/exemple/app/quizs")
    r = appeler()
    assert not r.is_error and r.structured_content["total"] == 4


def test_sans_application_spring(projet):
    (projet / "backend" / "src" / "main" / "java" / "com" / "exemple" / "app" / "Application.java").unlink()
    r = appeler()
    assert r.is_error and "SPRING_SOURCES" in r.content[0].text
