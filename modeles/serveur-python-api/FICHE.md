# Fiche de l'outil `consulter_element`

> Remplis la fiche **avant** d'écrire le code. Modèle vierge : `modeles/config/fiche-outil.md` du cours.

| Case | Contenu |
|---|---|
| **Intention (une seule)** | Connaître le nom et le statut d'un élément de l'API à partir de son identifiant. |
| **Lecture ou écriture** | Lecture seule (`GET`). Aucune création, modification ni suppression. |
| **Pire effet possible** | Envoyer la clé à un mauvais hôte → empêché par la serrure d'adresse (https + hôte autorisé) et par le refus des redirections. Utiliser une clé de production → empêché par la serrure de préfixe si `PREFIXE_CLE` est rempli. |
| **Secret** | Clé lue dans `MODELE_API_CLE` ou `~/.config/modele-api/cle` (droits 600). Jamais renvoyée, jamais journalisée, absente des messages d'erreur. |
| **Entrées** | `identifiant` : motif `^[A-Za-z0-9_-]{1,64}$` (ni `/`, ni `.` : impossible de viser un autre chemin de l'API). |
| **Sortie** | `identifiant`, `nom`, `statut`. Rien d'autre de la réponse. |
| **Bornes** | Délai de 10 s. Une seule requête par appel. |
| **Erreurs** | 401/403 → « vérifier la clé ». 404 → « vérifie l'identifiant ». 429 → « attends une minute ». 3xx → refusée. Autre code → le code seul, jamais le corps. Délai dépassé, réseau, réponse non JSON, champs absents → message dédié. |
| **Ce que le résultat ne prouve pas** | Que l'élément est dans le même état maintenant : c'est une photo au moment de l'appel. En sandbox, que le service réel se comporterait pareil. |
| **Description (premiers mots = mots de recherche)** | « Donne le nom et le statut d'un élément de l'API Exemple (lecture seule). » |
| **Règle de permission** | `allow` si la clé est une clé de test ; `ask` si c'est une clé de production (chaque appel sort de la machine). |
| **Tests** | Succès filtré ; clé absente des résultats et des journaux ; chaque code HTTP ; redirection jamais suivie ; délai ; non-JSON ; format changé ; identifiant dangereux ; serrure d'adresse ; serrure de clé ; droits du fichier ; clé absente ; variable prioritaire. |
