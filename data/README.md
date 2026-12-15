# Données

## Sources
**DVF géolocalisées** (data.gouv.fr, Licence Ouverte 2.0), données issues de la DGFiP.

| Données | Origine | Dans le dépôt ? |
|---|---|---|
| Paris 2021 à 2025 | `https://files.data.gouv.fr/geo-dvf/latest/csv/<année>/departements/75.csv.gz`, téléchargé automatiquement par le pipeline | Non (`data/raw/`, ignoré) |
| Nouveaux lots | Fichiers CSV au format DVF déposés dans `data/incoming/` | Oui |

**Période étudiée** : à partir du 02/01/2021. Chaque nouveau lot prolonge la période.

## Dossiers
- `raw/` : fichiers DVF téléchargés pendant l'exécution (non versionnés).
- `incoming/` : **déposer ici un nouveau lot** (CSV au format DVF, Paris). Le push sur `main` déclenche le pipeline.
- `archive/` : lots déjà intégrés. Le pipeline y déplace automatiquement chaque lot valide.

## Format d'un lot
Un lot doit contenir les 40 colonnes du format DVF géolocalisé (voir `src/config.py`, `COLONNES_DVF`).
Contrôles bloquants : schéma complet, département 75, dates lisibles et postérieures au 02/01/2021,
au plus 5 % de prix manquants sur les ventes.

## Créer un lot
**À partir du fichier national** (ex. ventes du 01/01/2026 au 02/01/2026) :
1. Télécharger "DVF 2026 (1er semestre)" sur la page "Demandes de valeurs foncières géolocalisées" de data.gouv.fr.
2. Lancer :
   ```
   python scripts/extraire_lot.py --source <fichier_national.csv.gz> --debut 2026-01-01 --fin 2026-01-02
   ```

**Lot synthétique de démonstration** (identifiants préfixés `SYN-`) :
```
python scripts/generer_lot_synthetique.py --debut 2026-02-01 --fin 2026-03-31 --ventes 2000 --variation 0.02
```
