"""Tests des règles de préparation."""
import pandas as pd

from src import config as cfg
from src.preparation import formater, preparer, regrouper_annees


def ligne(id_mut, type_local, surface, prix, pieces=2, date="2024-03-01", commune="75111"):
    d = {c: None for c in cfg.COLONNES_DVF}
    d.update({"id_mutation": id_mut, "date_mutation": pd.Timestamp(date), "nature_mutation": "Vente",
              "valeur_fonciere": prix, "code_commune": commune, "code_departement": "75",
              "type_local": type_local, "surface_reelle_bati": surface,
              "nombre_pieces_principales": pieces, "nombre_lots": 1, "lot1_numero": "1"})
    return d


def donnees():
    return pd.DataFrame([
        ligne("A", "Appartement", 40, 400_000),                      # vente simple : gardée
        ligne("A", "Dépendance", None, 400_000),                     # cave de la même vente
        ligne("B", "Appartement", 40, 5_000_000),                    # vente en bloc (2 logements)
        ligne("B", "Appartement", 60, 5_000_000, pieces=3),
        ligne("C", "Appartement", 5, 100_000),                       # surface < 9 m²
        ligne("D", "Appartement", 40, 1.0),                          # prix symbolique
        ligne("E", "Appartement", 40, 400_000),                      # doublon strict de E
        ligne("E", "Appartement", 40, 400_000),
        ligne("F", "Appartement", 40, 400_000, pieces=0),            # 0 pièce
    ])


def test_une_ligne_par_vente():
    propre, _ = preparer(donnees())
    assert propre["id_mutation"].is_unique


def test_regles_appliquees():
    propre, _ = preparer(donnees())
    assert set(propre["id_mutation"]) == {"A", "E"}
    assert propre["valeur_fonciere"].min() >= cfg.PRIX_MIN
    assert propre["surface_reelle_bati"].min() >= cfg.SURFACE_MIN


def test_annees_rares_regroupees():
    propre = pd.DataFrame({"annee": [2025] * cfg.MIN_VENTES_ANNEE + [2026] * 3})
    _, correspondance = regrouper_annees(propre)
    assert correspondance == {2025: 2025, 2026: 2025}


def test_reference_retiree():
    propre, _ = preparer(donnees())
    propre, _ = regrouper_annees(propre)
    X, _ = formater(propre, "Appartement")
    assert f"arr_{cfg.REF_ARRONDISSEMENT['Appartement']}" not in X.columns
