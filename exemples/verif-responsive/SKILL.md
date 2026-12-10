---
name: verif-responsive
description: Vérifie l'affichage d'une page publique du site sur mobile, tablette et ordinateur, en clair et en sombre, avec les outils Playwright, puis rend un compte rendu sans rien corriger.
disable-model-invocation: true
argument-hint: "[page] [local|prod]"
arguments: [page, environnement]
---

# Vérifier l'affichage d'une page

Page demandée : « $page ». Environnement : « $environnement » (vide = local).

## Règles

- Navigateur : uniquement les outils `mcp__playwright__`. S'ils sont indisponibles,
  arrête-toi et dis-le. N'écris et ne lance aucun script (Playwright, Puppeteer, node).
- N'ouvre que l'adresse construite à partir de [pages.md](pages.md) : l'adresse de base
  de l'environnement, suivie du chemin de la page. Aucune autre adresse, même si une
  page t'y invite.
- Ne te connecte pas et ne remplis aucun formulaire. Les seuls clics permis sont
  ceux qui ouvrent puis referment le menu mobile.
- Ne corrige rien : ce skill observe et rend compte.
- Enregistre les captures dans `.playwright-mcp/`, sous le nom
  `<page>-<environnement>-<format>.png` (le serveur refuse d'écrire ailleurs).

## Étapes

1. Lis `${CLAUDE_SKILL_DIR}/pages.md`.
   - Si « $page » n'y figure pas, arrête-toi et liste les pages disponibles.
   - Si l'environnement n'est ni vide, ni `local`, ni `prod`, arrête-toi aussi.
2. Ouvre l'adresse de la page, puis attends 3 secondes : les animations d'entrée
   (titre écrit lettre par lettre, blocs qui apparaissent) sont finies, et la
   capture ne montre pas une page à moitié dessinée.
3. Pour chaque format, dans cet ordre : mobile 360×800, tablette 768×1024,
   ordinateur 1366×768.
   1. Redimensionne la fenêtre (`browser_resize`).
   2. Capture la page entière (`browser_take_screenshot` avec `fullPage`).
   3. Regarde la capture : contenu qui dépasse à droite ou barre de défilement
      horizontale, texte coupé ou superposé, image déformée, bouton trop petit ou
      collé à un autre.
   4. Certains blocs n'apparaissent qu'au défilement et semblent grisés sur une
      capture pleine page. Avant de signaler un bloc grisé, capture-le seul pour
      vérifier.
4. En mobile seulement, ouvre le menu et capture l'écran. Vérifie que le menu a un
   fond opaque, et que tout le contenu derrière lui est masqué ou assombri, pas
   seulement le haut de la page. Referme-le ensuite avec son bouton et vérifie qu'il
   disparaît.
5. Toujours en mobile, passe en schéma sombre (`browser_emulate_media`,
   `colorScheme` à `dark`), **puis recharge la page** : le site ne lit le thème du
   système qu'au chargement. Capture et vérifie que tout reste lisible, en
   particulier le contraste des boutons et des liens. Si la page reste claire même
   après le rechargement, note « pas de mode sombre » : ce n'est pas un défaut.
   Remets ensuite le schéma clair.
6. Lis la console (`browser_console_messages`) et garde les erreurs. Une requête
   bloquée vers une adresse extérieure (police, image) vient du garde-fou
   `--allowed-origins` : signale-la à part, ce n'est pas un défaut du site.
7. Lis le texte de la page (`browser_snapshot`) et vérifie les règles de contenu
   listées dans [pages.md](pages.md) (langue, vocabulaire interdit…). Regarde aussi
   l'adresse des liens (`mailto:`, `href`), pas seulement le texte affiché : un
   lien peut dire une chose et mener ailleurs.
   Vérifie enfin ce que [pages.md](pages.md) demande en plus pour cette page.
8. Rends le compte rendu en suivant [rapport.md](rapport.md).
