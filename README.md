# Estimation du prix immobilier à Paris

Projet de machine learning : un modèle qui estime le prix de vente d'un logement à Paris à partir de sa
surface, de son nombre de pièces, de son arrondissement et de l'année de vente.

**Groupe** : [noms]
**Cours** : Structuring & Management of a ML project

## Démarche
1. **Itération 1 - CRISP-DM** (`notebooks/`) : Business Understanding, Data Understanding,
   Data Preparation, Modeling (régression linéaire, benchmark Ridge L2 / Lasso L1), Evaluation.
2. **Pipeline automatisé** (`src/`, `.github/workflows/`) : chaque nouveau lot de données relance
   automatiquement toute la chaîne et produit une nouvelle version du modèle.

## Données
DVF géolocalisées (data.gouv.fr), Paris, à partir du 02/01/2021. Voir [`data/README.md`](data/README.md).

## Pipeline automatisé

```
Nouveau lot poussé dans data/incoming/   (ou bouton "Run workflow" dans l'onglet Actions)
        │
        ▼  GitHub Actions
1. Ingestion      DVF Paris 2021-2025 (téléchargé) + lots archivés + nouveaux lots
2. Qualité        schéma, département, dates, prix manquants  →  ARRÊT si échec
3. Préparation    ventes d'un seul logement, nettoyage, variables (règles du notebook)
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
| Contrôles bloquants d'un lot | colonnes DVF complètes, département 75, dates lisibles et postérieures au 02/01/2021, prix manquants ≤ 5 % |
| Découpage train / test | 80 / 20, **stable** : chaque vente garde son affectation d'un run à l'autre |
| Choix du modèle | le plus simple, sauf si Ridge ou Lasso réduit le RMSE d'au moins 1 % |
| Critères de réussite | R² ≥ 0,70, erreur relative médiane ≤ 20 %, meilleur que la référence naïve |
| Acceptation d'une nouvelle version | R² appartements ≥ R² de la version en production - 0,01 |
| Années peu représentées | une année avec moins de 1 000 ventes est rattachée à l'année précédente |

Tous les paramètres sont dans [`src/config.py`](src/config.py).

**Suivre les versions** : [`models/registre.json`](models/registre.json) (historique, métriques, statut)
et `reports/runs/<date>_<version>/resume.md` (rapport de chaque exécution).

## Utilisation
**Ajouter des données** : déposer un lot au format DVF dans `data/incoming/` sur la branche `main`
(voir `data/README.md` pour créer un lot). Le pipeline démarre seul.

**Lancer manuellement** : onglet **Actions** → *Pipeline ML - estimation immobilière Paris* → **Run workflow**.

**En local ou dans Colab** :
```
pip install -r requirements.txt
python -m pytest -q
python -m src.pipeline
```

## Structure
```
.github/workflows/pipeline.yml   déclencheur GitHub Actions
notebooks/                       itération 1 CRISP-DM
src/                             code du pipeline (config, ingestion, qualite, preparation,
                                 modelisation, evaluation, pipeline)
scripts/                         création de lots (extraction, lot synthétique)
tests/                           tests automatiques
data/                            incoming/ (nouveaux lots), archive/ (lots intégrés)
models/                          versions du modèle + registre
reports/                         figures du notebook, rapports des runs
docs/                            consignes et compte rendu
```
