# Estimation du prix immobilier à Limoges

Projet de machine learning : un modèle qui estime le prix de vente d'un logement à Limoges
(codes postaux 87000, 87100, 87280) à partir de sa surface, de son nombre de pièces, de sa
localisation et de l'année de vente.

**Groupe** : [noms]
**Cours** : Structuring & Management of a ML project

## Itération 2 (appartements) : accès direct
| Contenu | Lien |
|---|---|
| Notebook de l'itération 2 (lecture sur GitHub) | [notebooks/Iteration_2_Appartements_Limoges.ipynb](notebooks/Iteration_2_Appartements_Limoges.ipynb) |
| Notebook de l'itération 2 (lecture, affichage plus rapide) | [nbviewer](https://nbviewer.org/github/Fotso12/estimation-immobiliere-paris/blob/main/notebooks/Iteration_2_Appartements_Limoges.ipynb) |
| Notebook de l'itération 2 (exécution dans Google Colab) | [Ouvrir dans Colab](https://colab.research.google.com/github/Fotso12/estimation-immobiliere-paris/blob/main/notebooks/Iteration_2_Appartements_Limoges.ipynb) |

Où trouver les points clés dans le notebook :
- **Préparation des données de l'itération 2** : parties 2, 3, 9.1 et 9.2
- **Comparaison des modèles** (régression linéaire, gradient boosting, forêt aléatoire) : parties 5 et 6
- **Améliorations étape par étape** (tableau `suivi`) : partie 9.3
- **Entraînement, validation et test** du modèle retenu : partie 9.4

## Accès rapide (itération 1)
| Contenu | Lien |
|---|---|
| Notebook Limoges (lecture sur GitHub) | [notebooks/Projet_Estimation_Immobiliere_Limoges.ipynb](notebooks/Projet_Estimation_Immobiliere_Limoges.ipynb) |
| Notebook Limoges (lecture, affichage plus rapide) | [nbviewer](https://nbviewer.org/github/Fotso12/estimation-immobiliere-paris/blob/main/notebooks/Projet_Estimation_Immobiliere_Limoges.ipynb) |
| Notebook Limoges (exécution dans Google Colab) | [Ouvrir dans Colab](https://colab.research.google.com/github/Fotso12/estimation-immobiliere-paris/blob/main/notebooks/Projet_Estimation_Immobiliere_Limoges.ipynb) |
| Exécutions du pipeline (GitHub Actions) | [onglet Actions](../../actions) |
| Historique des versions du modèle | [models/](models/) |
| Rapports des exécutions | [reports/runs/](reports/runs/) |

> **Version Paris** : le travail réalisé initialement sur Paris (notebook, pipeline, versions v1 et v2)
> est conservé intact dans la branche [`paris`](../../tree/paris).

## Démarche
1. **Itération CRISP-DM** (`notebooks/`) : Business Understanding, Data Understanding,
   Data Preparation, Modeling (régression linéaire, benchmark Ridge L2 / Lasso L1), Evaluation.
2. **Pipeline automatisé** (`src/`, `.github/workflows/`) : chaque nouveau lot de données relance
   automatiquement toute la chaîne et produit une nouvelle version du modèle.

## Données
DVF géolocalisées, édition officielle (data.gouv.fr), commune de Limoges (code INSEE 87085) :
les 5 années glissantes publiées (à partir de juillet 2021), prolongées par les nouveaux lots. Voir [`data/README.md`](data/README.md).

## Pipeline automatisé

```
Nouveau lot poussé dans data/incoming/   (ou bouton "Run workflow" dans l'onglet Actions)
        │
        ▼  GitHub Actions
1. Ingestion      fichiers nationaux officiels (filtrés sur Limoges) + lots archivés + nouveaux lots
2. Qualité        schéma, commune, dates, prix manquants  →  ARRÊT si échec
3. Préparation    ventes d'un seul logement, nettoyage, variables
4. Modélisation   régression linéaire, Ridge (L2), Lasso (L1)
5. Évaluation     référence naïve, critères de réussite, choix du modèle
6. Versionnement  models/vN/ + registre ; décision par rapport à la version en production
        │
        ▼
Commit automatique : models/, reports/runs/, lot déplacé dans data/archive/
```

**Règles**
| Règle | Valeur |
|---|---|
| Zone | commune de Limoges (87085) ; localisation dans le modèle : code postal |
| Contrôles bloquants d'un lot | colonnes DVF complètes, commune de Limoges, dates lisibles (pas avant 2021 ni dans le futur), prix manquants ≤ 5 % |
| Seuils de nettoyage | fixés à partir de l'analyse exploratoire de Limoges (`src/config.py`) ; le pipeline refuse de tourner tant qu'ils ne sont pas validés |
| Découpage train / test | 80 / 20, **stable** : chaque vente garde son affectation d'un run à l'autre |
| Choix du modèle | le plus simple, sauf si Ridge ou Lasso réduit le RMSE d'au moins 1 % |
| Critères de réussite | R² ≥ 0,70, erreur relative médiane ≤ 20 %, meilleur que la référence naïve |
| Acceptation d'une nouvelle version | R² appartements ≥ R² de la version en production - 0,01 |
| Années peu représentées | rattachées à l'année précédente (moins de 10 % des ventes d'une année médiane) |

Tous les paramètres, y compris la ville étudiée, sont dans [`src/config.py`](src/config.py).

**Suivre les versions** : `models/registre.json` (historique, métriques, statut)
et `reports/runs/<date>_<version>/resume.md` (rapport de chaque exécution).

## Utilisation
**Ajouter des données** : déposer un lot au format DVF dans `data/incoming/` sur la branche `main`
(voir `data/README.md`). Le pipeline démarre seul.

**Lancer manuellement** : onglet **Actions** → *Pipeline ML - estimation immobilière* → **Run workflow**.

**En local ou dans Colab** :
```
pip install -r requirements.txt
python -m pytest -q
python -m src.pipeline
```

## Tests
Les tests (`tests/`) vérifient les règles du pipeline sans télécharger de données :

| Fichier | Ce qui est vérifié |
|---|---|
| `test_qualite.py` | contrôles bloquants d'un lot (schéma, commune, dates, prix manquants) |
| `test_preparation.py` | nettoyage, une ligne par vente, regroupement des années rares, modalités de référence |
| `test_evaluation.py` | métriques, référence naïve, choix du modèle, critères de réussite, règle d'acceptation |

Ils sont lancés automatiquement à chaque modification de `src/` ou `tests/` (workflow
*Tests automatiques*) et avant chaque exécution du pipeline. En local : `python -m pytest -q`.

## Structure
```
.github/workflows/pipeline.yml   déclencheur GitHub Actions (pipeline)
.github/workflows/tests.yml      tests à chaque modification du code
notebooks/                       analyse CRISP-DM
src/                             code du pipeline (config, ingestion, qualite, preparation,
                                 modelisation, evaluation, pipeline)
scripts/                         création de lots (extraction, lot synthétique)
tests/                           tests automatiques
data/                            incoming/ (nouveaux lots), archive/ (lots intégrés)
models/                          versions du modèle + registre
reports/                         figures du notebook, rapports des runs
docs/                            consignes et compte rendu
```
