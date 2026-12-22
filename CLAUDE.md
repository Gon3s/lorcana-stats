# Lorcana Stats

Tableau de bord statique pour Disney Lorcana : l'utilisateur importe un CSV exporté de [duels.ink](https://duels.ink), tout le
calcul se fait dans son navigateur. Fonctionnalités, structure des dossiers et lancement local : [README.md](README.md).

## Commandes

- `npm ci`, puis `npm run build` : régénère `css/tailwind.css` et `vendor/`.
- Serveur local : `python3 -m http.server 8000`. Les modules ES ne se chargent pas en `file://`.
- Rendu d'une page : skill [verify](.claude/skills/verify/SKILL.md). Le projet n'a aucun test automatisé : c'est le seul contrôle
  du comportement réel.

## Fichiers générés

`css/tailwind.css` et `vendor/` sont générés **et versionnés**. Ne pas les modifier à la main.

- Relancer `npm run build` et committer le résultat après tout changement de classe Tailwind dans le HTML ou le JS, de
  `tailwind.config.js`, de `css/tailwind.input.css`, ou de version de Tailwind, Chart.js ou PapaParse.
- Tailwind analyse tout le dépôt, sauf la documentation et `scripts/`, exclus dans `css/tailwind.input.css`. Y ajouter tout nouveau
  dossier qui ne contient pas d'interface.
- La CI régénère ces fichiers et échoue s'ils diffèrent. Une PR Dependabot qui change Chart.js ou PapaParse échoue donc tant que
  `vendor/` n'est pas régénéré sur sa branche.

## CI, protection et déploiement

- `main` est protégée : passer par une PR, à jour avec `main`, avec `🎨 Build CSS`, `🔍 Syntaxe JS` et `📂 Intégrité des assets` verts.
  Renommer un de ces jobs bloque toutes les PR tant que la protection n'est pas mise à jour.
- `🎉 CI réussie` n'est pas un contrôle requis : ce job est ignoré quand un autre échoue, et GitHub compte un job ignoré comme réussi.
- **Merger sur `main` déploie en production** (GitHub Pages, et Vercel en miroir).
- La CI ne vérifie que la syntaxe, les fichiers générés et les fichiers référencés par `index.html`. Elle ne contrôle ni
  `decks.html`, ni les `console.log`, ni le rendu.

## Architecture

- **Deux pages** : `index.html` (`js/app.js`) et `decks.html` (`js/pages/decks.js`). Elles partagent le CSV enregistré dans
  `localStorage` (clés dans `js/constants.js`), `store.js`, `parser.js` et `ui/filter.js`.
- **Un module, une responsabilité** : `parser.js` ne fait que lire le CSV, `charts/mmr.js` ne fait que dessiner la courbe MMR.
- **Dépendances passées en paramètres** (`buildQueueFilter(allGames, setActiveQueue, onRerender)`), jamais lues dans `window`.
  Exceptions : `Chart` et `Papa`, chargés par `<script>` depuis `vendor/`.
- **État** : `store.js` est la seule source des parties et des filtres actifs. Ne pas en garder de copie dans un module.
- **Fonctions statistiques** (`groupBy`, `winStats`, `avg`, `buildBins`) : pures, dans `charts/registry.js`.
- **Graphiques** : toujours `destroyChart('cle')` avant `registerChart('cle', new Chart(…))`, sinon l'ancienne instance fuit.
- **Objet Game** : défini par le retour de `parseCSV`. Le parser accepte deux formats duels.ink, l'ancien (`My Colors`) et le
  nouveau (`your_deck_colors`) : un changement de champ se fait dans les deux branches. `dayOfWeek` et `hour` sont en heure locale.
- **HTML généré** : passer toute donnée du CSV par `esc()` (`utils/html.js`).

### Rendu du tableau de bord

- `renderFiltered(games)` affiche toutes les sections, au chargement comme à chaque changement de filtre. Ne pas recréer de rendu
  global séparé : une section échapperait aux filtres.
- `renderMMRSection()` et `renderMomentumSection()` sont à part : elles ignorent le filtre de file global et ont leur propre
  sélecteur, réglé sur la première file s'il y en a plusieurs, masqué sinon.
- `initTablePagination()` s'appelle une seule fois, au `DOMContentLoaded`.
- La matrice garde son calcul tant que la référence du tableau `games` ne change pas : ne pas modifier ce tableau en place.
- Les seuils (`MIN_MATCHUP_GAMES`, `TABLE_MAX_ROWS`…) sont dans `constants.js`.

### Ajouter une analyse

1. Créer `js/charts/<nom>.js` ou `js/advanced/<nom>.js`, qui exporte une seule fonction `render<Nom>(games)`.
2. L'appeler dans `renderFiltered` (`js/app.js`).
3. Ajouter son conteneur dans `index.html`, dans la section qui convient.

## Conventions

- Commentaires en français. `camelCase` pour les fonctions et variables, `UPPER_SNAKE_CASE` pour les constantes.
- Modules ES partout. `getElementById` et `dataset` plutôt que des chaînes de `querySelector`.
- Pas de `console.log` dans le code livré.
- Mise en page en classes Tailwind, avec les couleurs nommées de `tailwind.config.js` plutôt que des valeurs hexadécimales.
  Composants et animations dans `css/style.css`, avec les variables de son `:root` (`--gold`, `--surface`, `--win`…).
- Encres : passer par `js/utils/ink.js`.

## À ne pas faire

- Ajouter un bundler, un framework, un backend ou une API : le site est statique par choix, et les données restent chez l'utilisateur.
- Ajouter une dépendance npm chargée par le navigateur sans la copier dans `vendor/`, ou une bibliothèque utilitaire (jQuery, lodash).
- Remettre sans demande explicite une section retirée : winrate de mon deck, winrate par deck adverse, winrate par combinaison
  (redondants avec la matrice et le prédicteur), meilleur et pire deck (peu utile).
