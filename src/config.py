"""Paramètres du pipeline : zone étudiée, chemins, sources, seuils et règles de décision.

Toute évolution du projet (ville, période, seuils, règles) se fait dans ce fichier uniquement.
"""
from pathlib import Path

import numpy as np

# --- Zone étudiée ------------------------------------------------------------------------------
ZONE = "Limoges"
DEPARTEMENT = "87"                           # Haute-Vienne
COMMUNES = ["87085"]                          # code INSEE de Limoges (codes postaux 87000, 87100, 87280)
VARIABLE_LOCALISATION = "code_postal"         # variable qui décrit la localisation dans le modèle

# --- Période ------------------------------------------------------------------------------------
# Aucune date de début ni de fin n'est fixée : la période va de la première date disponible
# dans les données de la première année jusqu'à la dernière date disponible (lots compris).
ANNEES_BASE = [2021, 2022, 2023, 2024, 2025]  # fichiers téléchargés à chaque exécution
ANNEE_DEBUT = ANNEES_BASE[0]                  # un lot ne peut pas contenir de dates antérieures

# --- Chemins -------------------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
DATA_RAW = RACINE / "data" / "raw"            # DVF téléchargé pendant le run (non versionné)
INCOMING = RACINE / "data" / "incoming"       # nouveaux lots : un dépôt ici déclenche le pipeline
ARCHIVE = RACINE / "data" / "archive"         # lots déjà intégrés
MODELS = RACINE / "models"                    # modèles versionnés + registre
REGISTRE = MODELS / "registre.json"
RUNS = RACINE / "reports" / "runs"            # un rapport par exécution

# --- Source des données de base ---------------------------------------------------------------
URL_DVF = "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/departements/{dep}.csv.gz"

# Colonnes attendues dans tout fichier DVF géolocalisé (schéma contrôlé en qualité)
COLONNES_DVF = [
    "id_mutation", "date_mutation", "numero_disposition", "nature_mutation", "valeur_fonciere",
    "adresse_numero", "adresse_suffixe", "adresse_nom_voie", "adresse_code_voie", "code_postal",
    "code_commune", "nom_commune", "code_departement", "ancien_code_commune", "ancien_nom_commune",
    "id_parcelle", "ancien_id_parcelle", "numero_volume",
    "lot1_numero", "lot1_surface_carrez", "lot2_numero", "lot2_surface_carrez",
    "lot3_numero", "lot3_surface_carrez", "lot4_numero", "lot4_surface_carrez",
    "lot5_numero", "lot5_surface_carrez", "nombre_lots", "code_type_local", "type_local",
    "surface_reelle_bati", "nombre_pieces_principales", "code_nature_culture", "nature_culture",
    "code_nature_culture_speciale", "nature_culture_speciale", "surface_terrain",
    "longitude", "latitude",
]
# Colonnes lues en texte (ce sont des codes, pas des nombres)
CODES_TEXTE = ["id_mutation", "code_postal", "code_commune", "code_departement", "id_parcelle",
               "ancien_code_commune", "lot1_numero", "lot2_numero", "lot3_numero",
               "lot4_numero", "lot5_numero"]
# Colonnes numériques (converties en nombres à la lecture ; texte invalide -> vide)
COLONNES_NUMERIQUES = ["valeur_fonciere", "surface_reelle_bati", "nombre_pieces_principales",
                       "surface_terrain", "nombre_lots", "longitude", "latitude"]

# --- Règles de préparation ------------------------------------------------------------------------
# Les seuils de prix dépendent du marché local : ils sont fixés à partir de l'analyse
# exploratoire de la zone (notebook Limoges, tâche 2.4 : percentiles 1 et 99 du prix au m²
# des ventes d'un seul logement, arrondis à la centaine).
# Tant que SEUILS_VALIDES vaut False, le pipeline refuse de s'exécuter.
SEUILS_VALIDES = True
TYPES = ["Appartement", "Maison"]
PRIX_MIN = 10_000                 # en dessous : vente symbolique
SURFACE_MIN = 9                   # surface minimale légale d'un logement (m²)
PIECES_MIN = 1                    # un logement à 0 pièce est une erreur de saisie
PRIX_M2_MIN, PRIX_M2_MAX = 600, 4_200   # Limoges : P1 = 600 €/m², P99 = 4 176 €/m² (notebook, 2.4)

# Références des variables indicatrices : la modalité la plus fréquente de chaque type de bien
# (choisie automatiquement) et la première année des données.
PART_MIN_ANNEE = 0.10             # une année avec moins de 10 % des ventes d'une année médiane
                                  # est rattachée à l'année précédente (catégorie trop petite)

# --- Protocole de test et modèles ---------------------------------------------------------------
TEST_SIZE = 0.2
RANDOM_STATE = 42
CV = 5
ALPHAS_RIDGE = np.logspace(-3, 4, 50)
ALPHAS_LASSO = np.logspace(-5, 0, 50)

# --- Contrôles qualité sur les nouveaux lots ----------------------------------------------------
MAX_PRIX_MANQUANTS_LOT = 0.05     # au-delà de 5 % de prix manquants sur les ventes : lot rejeté

# --- Critères de réussite et règle d'acceptation -------------------------------------------------
R2_MIN = 0.70                     # critère data mining (phase 1)
ERREUR_MEDIANE_MAX = 20.0         # critère métier (phase 1), en %
TOLERANCE_R2 = 0.01               # nouveau modèle accepté si R² >= R² en production - 0,01
GAIN_MIN_COMPLEXITE = 0.01        # Ridge/Lasso retenus seulement s'ils réduisent le RMSE d'au moins 1 %
