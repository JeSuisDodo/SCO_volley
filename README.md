# SCO Volley, matchs et résultats

Une seule page : prochains matchs, résultats, coupes et classements de toutes les équipes du SCO Volley (Angers).

## Fichiers

- `index.html` : la page, sans dépendance.
- `matchs.json` : les matchs et classements affichés.
- `calendriers/` : un agenda par équipe (`n2f.ics`, `sco1.ics`...), à ajouter dans Google Agenda.
- `maj_matchs.py` : relit les pages de la FFvolley et réécrit `matchs.json` et les agendas.
- `.github/workflows/maj-matchs.yml` : lance ce script chaque matin vers 7 h.

## Voir la page

La page n'a pas besoin d'être en ligne : sur GitHub, Code > Download ZIP, décompresser, puis ouvrir `index.html`.
Elle lit `matchs.json` directement dans ce dépôt : inutile de la télécharger de nouveau pour avoir les nouveaux résultats.

Chaque équipe a son lien direct, par exemple `index.html#n2f`.

## Agendas

Choisir une équipe sur la page, puis « Ajouter à Google Agenda ». L'agenda est lu dans le dépôt, par exemple :
https://raw.githubusercontent.com/JeSuisDodo/SCO_volley/main/calendriers/n2f.ics

L'action GitHub réécrit les agendas chaque matin avec les matchs. Google les relit ensuite de lui-même.

**Le dépôt doit rester public** et garder son nom, sinon la page et les agendas ne trouvent plus leurs données.

## Origine des données

Le serveur de la FFvolley était en maintenance le 26 décembre 2026 (retour annoncé pour début 2027 au plus tard).
Le premier relevé vient donc de copies de ses données :

- Score'n'co, le 26 décembre 2026 : équipes nationales, régionales, départementales et jeunes ;
- le site de l'ASLM, relevé FFvolley du 23 décembre 2026 : équipes loisir et Coupes de l'Anjou.

Tant que la FFvolley ne répond pas, le script garde ces données. Ensuite il lit directement son site.
Chaque poule relue sur la FFvolley porte alors `"source": "FFvolley"` dans `matchs.json`.

## À entretenir

- **Nouvelle phase ou nouvelle poule** : ajouter une ligne dans `POULES` (`maj_matchs.py`), avec le code de la valeur `poule=` de l'adresse FFvolley.
- **Coupes de France jeunes** : la poule change à chaque tour, elles se complètent à la main dans `matchs.json` (coupes sans `code`). Leurs matchs sont rattachés à l'équipe 1 de la catégorie.
- **Nouvelle saison** : changer `SAISON` et les codes de poule dans `maj_matchs.py`.
