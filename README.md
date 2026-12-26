# SCO Volley, matchs et résultats

Une seule page : prochains matchs, résultats, coupes et classements de toutes les équipes du SCO Volley (Angers).

## Fichiers

- `index.html` : la page, sans dépendance.
- `matchs.json` : les matchs et classements affichés.
- `calendriers/` : un agenda par équipe (`n2f.ics`, `sco1.ics`...), à ajouter dans Google Agenda.
- `maj_matchs.py` : relit les pages de la FFvolley et réécrit `matchs.json` et les agendas.
- `.github/workflows/maj-matchs.yml` : lance ce script chaque matin vers 7 h.

## Mettre la page en ligne

Dans le dépôt : Settings > Pages > Deploy from a branch, branche `main`, dossier `/ (root)`.
L'adresse sera https://jesuisdodo.github.io/SCO_volley/

Chaque équipe a son lien direct, par exemple `#n2f`, `#n3m` ou `#sco1`.

Pour voir la page sur son ordinateur : `python3 -m http.server`, puis http://localhost:8000.

## Agendas

Choisir une équipe sur la page, puis « Ajouter à Google Agenda ». Les agendas sont réécrits chaque matin avec les matchs ;
Google les relit ensuite de lui-même, avec un délai qui peut atteindre 12 heures.
Les liens ne marchent qu'une fois GitHub Pages activé. Si l'adresse du site change, modifier `SITE` dans `maj_matchs.py`
et dans `index.html` : les personnes déjà abonnées devront s'abonner de nouveau.

## Origine des données

Le serveur de la FFvolley était en maintenance le 26 décembre 2026 (retour annoncé pour début 2027 au plus tard).
Le premier relevé vient donc de copies de ses données :

- Score'n'co, le 26 décembre 2026 : équipes nationales, régionales, départementales et jeunes ;
- le site de l'ASLM, relevé FFvolley du 23 décembre 2026 : équipes loisir et Coupes de l'Anjou.

Tant que la FFvolley ne répond pas, le script garde ces données. Ensuite il lit directement son site.

## À entretenir

- **Nouvelle phase ou nouvelle poule** : ajouter une ligne dans `POULES` (`maj_matchs.py`), avec le code de la valeur `poule=` de l'adresse FFvolley.
- **Coupes de France jeunes** : la poule change à chaque tour, elles se complètent à la main dans `matchs.json` (coupes sans `code`). Leurs matchs sont rattachés à l'équipe 1 de la catégorie.
- **Nouvelle saison** : changer `SAISON` et les codes de poule dans `maj_matchs.py`.
