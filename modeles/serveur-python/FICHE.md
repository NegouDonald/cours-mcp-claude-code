# Fiche de l'outil `chercher_marqueurs`

> Remplis la fiche **avant** d'écrire le code. Si tu ne sais pas remplir une case, l'outil n'est pas encore assez précis.
> Modèle vierge : `modeles/config/fiche-outil.md` du cours.

| Case | Contenu |
|---|---|
| **Intention (une seule)** | Trouver où sont les marqueurs TODO / FIXME / HACK / XXX dans le projet. |
| **Lecture ou écriture** | Lecture seule. Aucun fichier modifié, aucun réseau. |
| **Pire effet possible** | Lire un fichier hors du projet → empêché : le dossier est résolu puis comparé à la racine, et les liens qui sortent du projet sont ignorés. |
| **Entrées** | `marqueur` : liste fermée TODO, FIXME, HACK, XXX (défaut TODO). `dossier` : chemin relatif, motif `^[A-Za-z0-9_./-]*$`, 200 caractères au plus (défaut : tout le projet). `limite` : 1 à 200 (défaut 50). |
| **Sortie** | `total`, `affiches`, `tronque`, `marqueurs` (liste de `fichier`, `ligne`, `texte` coupé à 160 caractères), `conseil`. |
| **Bornes** | 200 lignes au plus, fichiers de plus de 1 Mo ignorés, dossiers lourds ignorés (`.git`, `node_modules`, `.venv`, `dist`, `build`, `target`…). |
| **Erreurs** | Dossier hors du projet → « Donne un chemin relatif sans « .. » ». Dossier inexistant → « Donne un chemin relatif à la racine, ou laisse vide ». Entrée hors schéma → refusée par le SDK avec le détail. |
| **Ce que le résultat ne prouve pas** | Qu'il n'y a pas d'autres marqueurs : les fichiers ignorés ne sont pas lus, et un marqueur écrit autrement (`todo`, `@todo`) n'est pas trouvé. |
| **Description (premiers mots = mots de recherche)** | « Cherche les marqueurs TODO, FIXME, HACK ou XXX dans les fichiers du projet (lecture seule). » + ce qui est ignoré + quoi faire si c'est tronqué. |
| **Règle de permission** | `"allow": ["mcp__modele-python__chercher_marqueurs"]` (lecture seule, bornée, sans réseau). |
| **Tests** | Trouve et ignore ce qu'il faut ; sortie bornée ; refus de `../` ; dossier inconnu ; entrée hors schéma ; lancement réel en stdio. |
