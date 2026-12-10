# Fiche de l'outil `<nom_de_l_outil>`

> À remplir **avant** d'écrire le code, puis à garder à côté du serveur (`FICHE.md`).
> Si tu ne sais pas remplir une case, l'outil n'est pas encore assez précis : c'est le moment d'en parler avec Claude, pas d'écrire du code.

| Case | Contenu |
|---|---|
| **Intention (une seule)** | Une phrase, un verbe. Si tu écris « et », tu as peut-être deux outils. |
| **Lecture ou écriture** | Lecture seule / écriture réversible / écriture irréversible. Une écriture = un outil séparé de la lecture. |
| **Pire effet possible** | Ce qui arrive si Claude l'appelle avec les pires arguments permis par le schéma. Et ce qui l'empêche : schéma, serrure dans le code, permission. |
| **Secret** | Aucun / lequel, où il est lu, et la preuve qu'il ne revient jamais à Claude ni dans les journaux. |
| **Entrées** | Pour chacune : type, liste fermée ou motif, bornes, valeur par défaut, description d'une ligne. |
| **Sortie** | Les champs renvoyés, et seulement eux. Comment Claude sait si c'est tronqué. |
| **Bornes** | Nombre maximal de résultats, taille, délai, nombre d'appels externes. |
| **Erreurs** | Pour chaque erreur prévue : le message, qui dit **quoi corriger**. |
| **Ce que le résultat ne prouve pas** | La limite que Claude doit répéter à l'utilisateur. Elle va aussi dans la description. |
| **Description (premiers mots = mots de recherche)** | Ce que fait l'outil, quand l'utiliser, la limite principale, « lecture seule » s'il l'est. Moins de 4 096 caractères, l'essentiel au début. |
| **Règle de permission** | `allow` / `ask` / `deny`, et pourquoi. |
| **Tests** | Un test par ligne de cette fiche. Et le test qui casse : quelle règle retirer pour vérifier qu'un test échoue. |
