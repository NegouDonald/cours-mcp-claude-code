# Fiche de l'outil `routes`, version 2 (exercice de conception)

> Cette fiche a été écrite pendant le module 5, pour Olia-Learn, **avant** l'implémentation.
> Le serveur de ce dossier est la version 1 (annotations seules). Implémenter cette v2 est
> l'exercice du niveau 5 du parcours. Les règles de calcul ci-dessous sont un bon exemple
> de fiche précise : chaque phrase devient un test.

## Intention

Dire qui peut appeler chaque route HTTP du backend : l'accès effectif, calculé à
partir de la configuration de sécurité (SecurityConfig) et des annotations.

## Un seul outil

On enrichit `routes` au lieu d'en créer un second : même intention (connaître les
routes et leur accès), même permission (lecture). Deux outils dont les résultats se
recoupent feraient hésiter Claude. On garde le nom `routes` : la règle
`mcp__routes-spring__routes` de `.claude/settings.json` en dépend.
(Renommer un outil casse silencieusement les permissions qui le citent.)

## Entrées

| Nom | Type | Contrainte |
|---|---|---|
| `module` | texte, facultatif | motif `^[A-Za-z_][A-Za-z0-9_]*$` ; vide = tous les modules |
| `filtre` | `toutes`, `publiques` ou `a_verifier` | `toutes` par défaut ; remplace `sans_protection` |

## Sortie

`total`, `routes`, `attention`. Pour chaque route :

| Champ | Exemple |
|---|---|
| `methode` | `GET` |
| `chemin` | `/api/courses/my` |
| `fichier` | `courses/controller/CourseController.java:99` |
| `regle_config` | `permitAll() — SecurityConfig.java:69` |
| `annotation` | `@PreAuthorize("hasRole('TEACHER')")` ou `aucune` |
| `acces_effectif` | `public`, `connecté`, `rôle TEACHER`, `personne`, `conditionnel : <expression>` ou `incertain` |
| `alerte` | texte, ou vide |

### Calcul de l'accès effectif

- La configuration de sécurité est le fichier Java qui contient `authorizeHttpRequests`.
- `regle_config` est la **première** règle qui correspond à la méthode et au chemin,
  dans l'ordre du fichier ; `anyRequest()` si aucune autre ne correspond.
- Correspondance des chemins : dans une règle, `*` et `{…}` valent un segment, `**`
  vaut zéro segment ou plus. Un segment variable de la route (`{id}`) ne correspond
  qu'à `*`, `{…}` ou `**` dans une règle, jamais à un mot fixe.
- L'accès exige **les deux** : la règle de configuration **et** l'annotation.
  - `permitAll()` + `hasRole('TEACHER')` → `rôle TEACHER`
  - `authenticated()` + aucune annotation → `connecté`
  - deux exigences de rôles → les rôles communs
  - `denyAll()` → `personne`
- Une expression que le serveur ne sait pas réduire à des rôles
  (ex. `#id == principal.id`) → `conditionnel : <expression>`.

### Alertes (le filtre `a_verifier` ne garde que ces routes)

1. Une écriture (POST, PUT, PATCH, DELETE) dont l'accès effectif est `connecté` :
   « écriture ouverte à tout utilisateur connecté ».
2. Un chemin qui contient `{userId}` ou `{studentId}` avec un accès `connecté` :
   « données d'un autre utilisateur : vérifier que l'appelant ne lit que les siennes ».
3. Un accès `incertain`.

### Taille

La réponse doit rester sous 10 000 tokens. Au-delà de 100 routes, l'outil refuse et
demande de préciser (erreur 3). Seuil à ajuster après mesure sur le vrai backend.

## Description (texte exact lu par Claude)

> Routes HTTP du backend Spring du projet et qui peut les appeler : accès effectif calculé
> à partir de SecurityConfig (première règle qui correspond) et des annotations
> @PreAuthorize, @Secured et @RolesAllowed. À utiliser pour un audit d'accès, ou avec
> filtre="a_verifier" pour trouver les écritures ouvertes à tout utilisateur connecté
> et les accès aux données d'autres utilisateurs. Ne voit pas les vérifications faites
> dans les services (par exemple « l'enseignant est-il l'auteur de la formation ? ») :
> une alerte est une route à vérifier, pas une faille prouvée. Lecture seule.

## Erreurs (message exact)

1. Module inconnu : « Module inconnu : X. Modules existants : a, b, c. »
2. Configuration introuvable : « Configuration de sécurité introuvable (aucun fichier
   avec authorizeHttpRequests) : impossible de calculer l'accès effectif. »
3. Trop de routes : « N routes : trop pour une seule réponse. Précise un module
   (modules : a, b, c) ou utilise filtre="a_verifier". »

Une règle de configuration illisible (écrite avec une constante, par exemple) n'est
pas une erreur. Elle est citée avec sa ligne dans `attention`, et toute route dont la
règle trouvée vient **après** elle est marquée `incertain`. Le serveur ne devine jamais.

## Permission

Lecture seule : `allow` sur `mcp__routes-spring__routes` (déjà en place).

## Ce que l'outil ne fait pas

- Il ne voit pas les vérifications faites dans les services ou les contrôleurs
  (propriétaire, auteur de la formation).
- Il ne lance pas l'application et n'appelle aucune route.
- Il ne modifie aucun fichier.
