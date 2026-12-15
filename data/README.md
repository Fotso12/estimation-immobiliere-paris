# Données

## Sources
**DVF géolocalisées** (data.gouv.fr, Licence Ouverte 2.0), données issues de la DGFiP.

| Données | Origine | Dans le dépôt ? |
|---|---|---|
| Haute-Vienne 2021 à 2025 | `https://files.data.gouv.fr/geo-dvf/latest/csv/<année>/departements/87.csv.gz`, téléchargé automatiquement par le pipeline puis filtré sur Limoges (code INSEE 87085) | Non (`data/raw/`, ignoré) |
| Nouveaux lots | Fichiers CSV au format DVF déposés dans `data/incoming/` | Oui |

**Période** : aucune borne fixée à la main. Elle va de la première date disponible dans les données
de 2021 jusqu'à la dernière date disponible (lots compris).

**Zone** : commune de Limoges, tous codes postaux confondus (87000, 87100, 87280).

## Dossiers
- `raw/` : fichiers DVF téléchargés pendant l'exécution (non versionnés).
- `incoming/` : **déposer ici un nouveau lot** (CSV au format DVF, Limoges). Le push sur `main` déclenche le pipeline.
- `archive/` : lots déjà intégrés. Le pipeline y déplace automatiquement chaque lot valide.

## Format d'un lot
Un lot doit contenir les 40 colonnes du format DVF géolocalisé (voir `src/config.py`, `COLONNES_DVF`).
Contrôles bloquants : schéma complet, commune de Limoges uniquement, dates lisibles (pas avant 2021
ni dans le futur), au plus 5 % de prix manquants sur les ventes.

## Créer un lot
**À partir du fichier national** (ex. toutes les ventes de Limoges publiées pour 2026) :
1. Télécharger le fichier de l'année sur la page "Demandes de valeurs foncières géolocalisées" de data.gouv.fr
   (ex. "DVF 2026 (1er semestre)", fichier `full-2026-s1.csv.gz`).
2. Lancer :
   ```
   python scripts/extraire_lot.py --source <fichier_national.csv.gz> --debut 2026-01-01 --fin 2026-12-31
   ```
   Le script garde Limoges, nomme le lot d'après ses vraies dates et l'écrit dans `data/incoming/`.

**Lot synthétique de démonstration** (identifiants préfixés `SYN-`) :
```
python scripts/generer_lot_synthetique.py --debut 2026-07-01 --fin 2026-09-30 --ventes 500 --variation 0.02
```

**Ne jamais ajouter au dépôt** les fichiers nationaux ou départementaux (plusieurs dizaines à
centaines de Mo) : seuls les lots extraits, de petite taille, sont versionnés.
