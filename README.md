# Ski App

Site web qui aide les skieurs du week-end à choisir **la bonne station de ski en Suisse** : météo MétéoSuisse comparée à 4 autres modèles, neige, difficulté des pistes, trajet et **prix réel du forfait**, avec un lien direct vers la billetterie officielle.

Projet scolaire – CPNV, TECH ES 2e année (Projet Création d'entreprise, étape Value Proposition Canvas).

## Pages

| Page | Contenu |
|---|---|
| `index.html` | Classement des stations, filtres (jour, départ, niveau, personnes, budget), carte |
| `station.html?id=…` | Fiche station : météo des 5 sources, prix et billetterie, neige et pistes, trajet, budget |
| `comparer.html?a=…&b=…` | Comparaison de 2 stations |
| `sources.html` | D'où viennent les données |

## Données

| Fichier | Source | Mise à jour |
|---|---|---|
| `data/prix.json` | Tarifs officiels relevés à la main (`scripts/make_prix.py`) | À la main |
| `data/stations.json` | OpenSkiMap (© contributeurs OpenStreetMap, ODbL) | Automatique, 1 fois par jour |
| `data/meteo.json` | MétéoSuisse (ICON-CH) + ECMWF via Open-Meteo (lien vers la météo LANDI sur chaque fiche) | Automatique, toutes les 6 h |
| `data/recharge.json` | Bornes de recharge publiques, Office fédéral de l'énergie (je-recharge-mon-auto.ch) | Automatique, 1 fois par jour |

La mise à jour automatique est faite par la GitHub Action `.github/workflows/donnees.yml`. On peut aussi la lancer à la main : onglet **Actions** → « Mise à jour des données » → **Run workflow**.

### Modifier un prix

1. Ouvrir `scripts/make_prix.py` et changer la ligne de la station (prix, type, source, lien billetterie).
2. Lancer `python scripts/make_prix.py` (ou modifier directement `data/prix.json`).
3. Commit + push : l'Action reconstruit la liste des stations et la météo.

## Mise en ligne (GitHub Pages)

Settings → Pages → Source : **Deploy from a branch**, branche `main`, dossier `/ (root)`.
Le site est ensuite disponible sur `https://<pseudo>.github.io/ski-app/`.

## Limites

- Les prix peuvent changer (prix dynamiques) : toujours vérifier sur la billetterie officielle.
- La neige au sol est calculée par un modèle météo, pas mesurée par la station.
- Les durées de trajet sont des estimations à vol d'oiseau.
