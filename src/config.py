"""Paramètres du pipeline : chemins, sources, seuils et règles de décision.

Toute évolution du projet (période, seuils, règles) se fait dans ce fichier uniquement.
"""
from pathlib import Path

import numpy as np

# --- Chemins -------------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
DATA_RAW = RACINE / "data" / "raw"            # DVF téléchargé pendant le run (non versionné)
INCOMING = RACINE / "data" / "incoming"       # nouveaux lots : un dépôt ici déclenche le pipeline
ARCHIVE = RACINE / "data" / "archive"         # lots déjà intégrés
MODELS = RACINE / "models"                    # modèles versionnés + registre
REGISTRE = MODELS / "registre.json"
RUNS = RACINE / "reports" / "runs"            # un rapport par exécution

# --- Source des données de base ---------------------------------------------------------------
URL_DVF = "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/departements/{dep}.csv.gz"
DEPARTEMENT = "75"
ANNEES_BASE = [2021, 2022, 2023, 2024, 2025]
DATE_DEBUT = "2021-01-02"                     # première date de la période étudiée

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

# --- Règles de préparation (justifiées en phase 2 du notebook) -----------------------------------
TYPES = ["Appartement", "Maison"]
PRIX_MIN = 10_000                 # ventes symboliques en dessous
SURFACE_MIN = 9                   # surface minimale légale d'un logement (m²)
PIECES_MIN = 1                    # un logement à 0 pièce est une erreur de saisie
PRIX_M2_MIN, PRIX_M2_MAX = 3_000, 30_000   # bornes de marché à Paris (€/m²)

# Références des variables indicatrices (catégorie retirée)
REF_ARRONDISSEMENT = {"Appartement": 1, "Maison": 16}   # 16e : arrondissement le plus représenté pour les maisons
REF_ANNEE = 2021
MIN_VENTES_ANNEE = 1_000          # une année avec moins de ventes est rattachée à l'année précédente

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
