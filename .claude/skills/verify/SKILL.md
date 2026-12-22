---
name: verify
description: Vérifie le rendu réel de Lorcana Stats (tableau de bord et page Mes Decks) par des captures headless avec le CSV d'exemple. À utiliser dès qu'une page, un module JS, un style ou une dépendance change, ou quand l'utilisateur demande de voir ou de vérifier une page.
---

# Vérifier un changement

Le projet n'a pas de test, et la CI ne regarde que la syntaxe et les fichiers générés. Une page peut perdre ses marges ou un
graphique avec une CI verte : seule une capture relue le montre.

## 1. Fichiers générés

```bash
npm ci && npm run build && git status --short css/tailwind.css vendor/
```

Un fichier listé doit être committé avec le changement, sinon la CI échoue.

## 2. Capturer

Depuis la racine, avec le dossier temporaire de la session pour `<dossier>` :

```bash
python3 scripts/capture_ui.py index.html decks.html --out <dossier>
```

Une capture bureau (1280 px) et une mobile (390 px) par page, avec `data/game-history.csv` chargé. Les messages
de la console du navigateur sont affichés et font échouer la commande.

La capture couvre tout le tableau de bord, mais seulement le haut de Mes Decks, bien plus longue. Elle sert à voir la mise en page. Pour lire une zone, cadrer dessus :

```bash
python3 scripts/capture_ui.py index.html --section "Matrice" --out <dossier>
```

- `--empty` : écran d'import, sans données.
- `--csv <fichier>` : autre export. Le CSV d'exemple est à l'ancien format duels.ink et ne contient qu'une file de jeu : un changement du
  parser ou des filtres de file demande un fichier au nouveau format (`your_deck_colors`) ou à plusieurs files, créé dans `<dossier>`.
  Ne jamais committer l'export réel d'un joueur.

## 3. Relire

Ouvrir chaque image et vérifier que le changement est visible, que les marges et les styles sont appliqués, que les graphiques sont
dessinés et que rien n'est coupé ou superposé, en bureau comme en mobile. Pour un changement de style ou de dépendance, capturer
aussi `main` et comparer.

Une capture montre l'état au chargement : filtres actionnés, pagination, glisser-déposer et image de partage ne sont pas couverts. Les
polices viennent de Google Fonts : sans réseau, le rendu diffère. Dire dans le compte rendu ce qui n'a pas été vu.

Corriger ce que la tâche a cassé, en deux tours au maximum. Un défaut antérieur est signalé, pas corrigé.
