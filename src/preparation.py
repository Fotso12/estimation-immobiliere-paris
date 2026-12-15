"""Étape 3 : préparation des données (règles de la phase 3 du notebook)."""
import numpy as np
import pandas as pd

from . import config as cfg
from .ingestion import convertir_numeriques


def preparer(df):
    """Données DVF brutes -> une ligne par vente d'un seul logement. Renvoie (propre, journal)."""
    df = convertir_numeriques(df)
    journal = [("0. Données brutes", len(df))]

    def noter(etape, data):
        journal.append((etape, len(data)))

    # --- Select Data ---
    d = df[df["nature_mutation"] == "Vente"]
    noter("1. Ventes uniquement", d)

    d = d.drop_duplicates(subset=[c for c in d.columns if c != "source"])
    noter("2. Sans doublons stricts", d)

    cles = ["id_mutation", "type_local", "surface_reelle_bati",
            "nombre_pieces_principales", "lot1_numero"]
    logements = d[d["type_local"].isin(cfg.TYPES)].drop_duplicates(subset=cles)
    noter("3. Lignes de logements dédoublonnées", logements)

    nb_logements = logements.groupby("id_mutation").size()
    un_seul = nb_logements[nb_logements == 1].index
    avec_local = d.loc[d["type_local"].astype(str).str.startswith("Local"), "id_mutation"].unique()
    c = logements[logements["id_mutation"].isin(un_seul)
                  & ~logements["id_mutation"].isin(avec_local)].copy()
    noter("4. Ventes d'un seul logement, sans local commercial", c)

    # --- Clean Data ---
    c = c[c["valeur_fonciere"].notna()]
    noter("5. Prix renseigné", c)
    c = c[c["valeur_fonciere"] >= cfg.PRIX_MIN]
    noter(f"6. Prix >= {cfg.PRIX_MIN} €", c)
    c = c[c["surface_reelle_bati"] >= cfg.SURFACE_MIN]
    noter(f"7. Surface >= {cfg.SURFACE_MIN} m²", c)
    c = c[c["nombre_pieces_principales"] >= cfg.PIECES_MIN]
    noter(f"8. Pièces >= {cfg.PIECES_MIN}", c)
    c["prix_m2"] = c["valeur_fonciere"] / c["surface_reelle_bati"]
    c = c[c["prix_m2"].between(cfg.PRIX_M2_MIN, cfg.PRIX_M2_MAX)]
    noter(f"9. Prix au m² entre {cfg.PRIX_M2_MIN} et {cfg.PRIX_M2_MAX} €", c)

    # --- Construct Data ---
    c["surface_terrain"] = c["surface_terrain"].fillna(0)
    c["nombre_lots"] = c["nombre_lots"].fillna(0)
    c["log_prix"] = np.log(c["valeur_fonciere"])
    c["log_surface"] = np.log(c["surface_reelle_bati"])
    c["log_terrain"] = np.log1p(c["surface_terrain"])
    c["arrondissement"] = c["code_commune"].astype(str).str[-2:].astype(int)
    c["annee"] = c["date_mutation"].dt.year

    colonnes = ["id_mutation", "date_mutation", "type_local", "valeur_fonciere", "log_prix",
                "surface_reelle_bati", "log_surface", "nombre_pieces_principales",
                "nombre_lots", "log_terrain", "arrondissement", "annee"]
    propre = c[colonnes].reset_index(drop=True)
    return propre, pd.DataFrame(journal, columns=["etape", "lignes"])


def regrouper_annees(propre):
    """Rattache chaque année trop peu représentée (< MIN_VENTES_ANNEE) à l'année précédente.

    Exemple : quelques jours de 2026 sont rattachés à 2025. Renvoie (propre, correspondance).
    """
    effectifs = propre["annee"].value_counts().sort_index()
    correspondance, courante = {}, None
    for annee, n in effectifs.items():
        if n >= cfg.MIN_VENTES_ANNEE or courante is None:
            courante = annee
        correspondance[int(annee)] = int(courante)
    propre = propre.copy()
    propre["annee_modele"] = propre["annee"].map(correspondance)
    return propre, correspondance


def formater(data, type_bien):
    """Sous-ensemble d'un type de bien -> (X, y), indicatrices avec références fixées."""
    num = ["log_surface", "nombre_pieces_principales", "nombre_lots"]
    if type_bien == "Maison":
        num.append("log_terrain")
    X = pd.get_dummies(data[num + ["arrondissement", "annee_modele"]],
                       columns=["arrondissement", "annee_modele"], prefix=["arr", "an"], dtype=int)
    references = [f"arr_{cfg.REF_ARRONDISSEMENT[type_bien]}", f"an_{cfg.REF_ANNEE}"]
    X = X.drop(columns=[r for r in references if r in X.columns])
    return X, data["log_prix"]
