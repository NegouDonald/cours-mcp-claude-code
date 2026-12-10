# 7. Concevoir des outils

> **Objectif :** concevoir des outils que Claude trouve, appelle correctement, et dont il comprend le résultat, avant d'écrire une ligne de code.

Un outil est une **interface pour un modèle**, pas pour un humain. Claude ne lit pas ton code : il lit un nom, une description, un schéma, puis un résultat. Tout se joue là.

## 7.1 Les sept règles

### Règle 1 — Une intention par outil

Une phrase, un verbe. Si la phrase contient « et », il y a peut-être deux outils.

| ❌ | ✅ |
|---|---|
| `gerer_paiements(action, ...)` avec `action` = lire, rembourser, annuler | `statut_paiement(transaction_id)` et, à part, `rembourser(transaction_id)` |
| `routes_v1` et `routes_v2` qui se recoupent | Un seul `routes`, enrichi (fiche v2 de `routes-spring`) |

Deux outils dont les résultats se recoupent font hésiter Claude. Un outil « couteau suisse » rend impossible une permission fine.

### Règle 2 — Séparer la lecture et l'écriture

La lecture se met en `allow`, l'écriture en `ask`. Si les deux sont dans le même outil, tu dois tout mettre en `ask`, et tu perds le bénéfice de la lecture libre.

### Règle 3 — Des entrées étroites

Chaque paramètre est le plus fermé possible : liste fermée plutôt que texte libre, motif plutôt que chaîne quelconque, bornes sur les nombres, valeur par défaut raisonnable.

| ❌ | ✅ |
|---|---|
| `dossier: str` | `dossier: Annotated[str, Field(pattern=r"^[A-Za-z0-9_./-]*$", max_length=200)]` + confinement dans le projet |
| `module: str` qui accepte `../secret` | motif `^[A-Za-z_][A-Za-z0-9_]*$` : impossible d'écrire un chemin |
| `filtre: str` | `filtre: Literal["toutes", "publiques", "a_verifier"]` |

Chaque entrée fermée, c'est un cas dangereux qui **ne peut pas** arriver, et un cas de moins à tester.

### Règle 4 — Une sortie filtrée et bornée

- **Filtrée** : seulement les champs utiles (règle du chapitre 6).
- **Bornée** : un nombre maximal de résultats, et Claude doit **savoir** quand c'est tronqué :

```python
return Resultat(total=len(trouves), affiches=len(affiches), tronque=tronque,
                marqueurs=affiches, conseil="… résultats non affichés : précise le dossier.")
```

Sans `total` ni `tronque`, Claude prend 50 résultats pour la totalité. Avec un `conseil`, il sait comment affiner au lieu de demander une limite plus grande.

### Règle 5 — Une description qui commence par les mots de recherche et dit ses limites

Claude choisit un outil sur les **premiers mots** de sa description. Structure qui marche :

1. **Ce que fait l'outil**, avec les mots que Claude cherchera (« routes HTTP », « marqueurs TODO », « statut d'un paiement ») ;
2. **Quand l'utiliser** ;
3. **La limite principale**, ce que le résultat ne prouve pas ;
4. **« Lecture seule »** s'il l'est.

> Liste les routes HTTP du backend Spring (méthode, chemin, annotation de sécurité, fichier:ligne). À utiliser pour cartographier l'API ou repérer les routes sans @PreAuthorize. Lecture seule. Limite : seules les annotations sont lues, pas la configuration globale de sécurité ni les vérifications faites dans les services.

Si la limite est importante, mets-la **aussi dans chaque réponse** (champ `attention` de `routes-spring`) : Claude relit plus souvent un résultat qu'une description.

### Règle 6 — Des erreurs qui aident Claude à se corriger

Une erreur est une **consigne** : ce qui ne va pas, et quoi faire.

| ❌ | ✅ |
|---|---|
| « Erreur » | « Module inconnu : cours. Modules existants : payments, quizs. » |
| « Chemin invalide » | « Le dossier doit être à l'intérieur du projet. Donne un chemin relatif sans « .. », par exemple src. » |
| « 401 » | « L'API refuse la clé. Demande à l'utilisateur de vérifier la clé installée. » |

Remarque la dernière : quand **Claude ne peut pas** corriger lui-même, l'erreur lui dit de **s'adresser à toi**, plutôt que de chercher un contournement.

### Règle 7 — Compléter l'outil que Claude complète toujours de la même façon

Si, après chaque appel, Claude refait le même travail (trier, croiser avec un autre fichier, calculer un champ), ce travail appartient à l'outil. Exemple : après `routes` v1, Claude allait toujours lire `SecurityConfig` pour savoir qui pouvait **vraiment** appeler chaque route, et se trompait parfois. La fiche v2 met ce calcul dans l'outil (`acces_effectif`), avec des règles écrites et testées.

## 7.2 La fiche : concevoir avant de coder

Chaque outil a sa fiche ([modèle vierge](../modeles/config/fiche-outil.md)), remplie **avant** le code :

| Case | La question |
|---|---|
| Intention | Une phrase, un verbe |
| Lecture ou écriture | Et si écriture : réversible ou non ? |
| Pire effet possible | Avec les pires arguments permis par le schéma. Et ce qui l'empêche |
| Secret | Où il est lu, et la preuve qu'il ne revient pas |
| Entrées | Type, liste fermée ou motif, bornes, défaut |
| Sortie | Les champs, et comment savoir si c'est tronqué |
| Bornes | Nombre, taille, délai |
| Erreurs | Le message exact de chacune |
| Ce que le résultat ne prouve pas | La limite à répéter |
| Description | Le texte exact |
| Permission | `allow` / `ask` / `deny`, et pourquoi |
| Tests | Un test par ligne de la fiche |

Une fiche se discute avec Claude **avant** le code : c'est là qu'on trouve les contradictions (dans la fiche v2 de `routes-spring`, le motif `^[A-Za-z]+$` refusait le module `gestion_video` : corrigé dans la fiche, pas après trois heures de débogage).

Exemple complet : [`exemples/routes-spring/FICHE-v2.md`](../exemples/routes-spring/FICHE-v2.md).

## 7.3 Classer un outil : trois questions

Au moment de la fiche, réponds déjà aux trois questions du chapitre 3, pour savoir quelle règle l'outil aura :

1. **Qu'est-ce qu'il change ?** Rien / ton environnement / le monde extérieur.
2. **Qu'est-ce qu'il fait entrer dans la conversation ?** Données publiques / données de l'appli / secrets.
3. **Peut-il faire ce que font les autres ?** Exécuter du code, appeler n'importe quelle adresse.

Si la réponse te gêne, **change la conception** (entrée plus étroite, sortie plus filtrée, outil séparé) plutôt que de compter sur la permission.

## 7.4 Nommer

- Verbe + objet, en minuscules : `chercher_marqueurs`, `statut_paiement`, `consulter_element`.
- Le nom fait partie des **règles de permission** : le changer plus tard casse ces règles sans prévenir. Choisis-le bien dès la fiche.
- Évite les noms génériques (`executer`, `requete`, `outil`) : Claude ne sait pas quand les utiliser, et toi non plus quand tu les classes.

## À retenir

1. **Une intention** par outil.
2. **Lecture et écriture séparées.**
3. **Entrées étroites** : listes fermées, motifs, bornes.
4. **Sortie filtrée et bornée**, avec `total`, `tronque`, `conseil`.
5. **Description** : mots de recherche d'abord, quand l'utiliser, limite, « lecture seule ».
6. **Erreurs = consignes**, et « demande à l'utilisateur » quand Claude ne peut pas corriger.
7. **Le travail que Claude refait toujours** va dans l'outil.

Et **la fiche avant le code**.

**Suite :** [8. Tester un serveur](08-tester.md)
