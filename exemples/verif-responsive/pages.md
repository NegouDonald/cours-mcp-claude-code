# Pages vérifiables

Le skill n'ouvre que les adresses de ce fichier : l'adresse de base d'un
environnement, suivie du chemin d'une page.

## Environnements

| Nom | Adresse de base |
|---|---|
| local | http://localhost:3000 |
| prod | https://À_REMPLACER |

Chaque adresse de base doit aussi figurer dans `--allowed-origins` du serveur
Playwright (`.mcp.json`), sinon la page est bloquée.

## Règles de contenu (toutes les pages)

- Tout texte visible est en français.
- À_REMPLACER : par exemple « aucun vocabulaire propre à un domaine n'est écrit en
  dur : la plateforme est généraliste ».

## Pages publiques (sans connexion)

| Nom | Chemin | À vérifier en plus |
|---|---|---|
| accueil | / | Pied de page : l'adresse e-mail affichée et celle du lien `mailto:` sont identiques. |
| À_REMPLACER | À_REMPLACER | |

<!-- Remplis ce tableau avec les routes publiques du frontend (par exemple App.jsx),
puis supprime ce commentaire et les lignes À_REMPLACER. -->
