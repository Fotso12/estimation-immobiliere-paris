# Données

## Sources
**DVF géolocalisées** (data.gouv.fr, Licence Ouverte 2.0), données issues de la DGFiP.

| Données | Origine | Dans le dépôt ? |
|---|---|---|
| Fichiers nationaux de l'édition officielle (2021 2nd semestre à 2025) | Page "Demandes de valeurs foncières géolocalisées" de data.gouv.fr, liens dans `src/config.py` (`SOURCES_BASE`) ; téléchargés par le pipeline, filtrés sur Limoges (code INSEE 87085) | Non (`data/raw/`, ignoré) |
| Nouveaux lots | Fichiers CSV au format DVF déposés dans `data/incoming/` | Oui |

**Période** : aucune borne fixée à la main. C'est celle de l'édition officielle (5 années glissantes,
à partir du 1er juillet 2021), prolongée par les lots, et elle est lue dans les données.
Le dossier `files.data.gouv.fr/geo-dvf/latest/csv` (fichiers par département) n'est pas utilisé :
data.gouv.fr le signale comme une archive d'une ancienne livraison.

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
