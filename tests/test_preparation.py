"""Tests des règles de préparation."""
import pandas as pd

from src import config as cfg
from src.preparation import formater, preparer, regrouper_annees


def ligne(id_mut, type_local, surface, prix, pieces=2, date="2024-03-01", code_postal="87000"):
    d = {c: None for c in cfg.COLONNES_DVF}
    d.update({"id_mutation": id_mut, "date_mutation": pd.Timestamp(date), "nature_mutation": "Vente",
              "valeur_fonciere": prix, "code_commune": cfg.COMMUNES[0], "code_postal": code_postal,
              "code_departement": cfg.DEPARTEMENT,
              "type_local": type_local, "surface_reelle_bati": surface,
              "nombre_pieces_principales": pieces, "nombre_lots": 1, "lot1_numero": "1"})
    return d


def donnees():
    return pd.DataFrame([
        ligne("A", "Appartement", 50, 80_000),                       # vente simple : gardée
        ligne("A", "Dépendance", None, 80_000),                      # cave de la même vente
        ligne("B", "Appartement", 40, 900_000),                      # vente en bloc (2 logements)
        ligne("B", "Appartement", 60, 900_000, pieces=3),
        ligne("C", "Appartement", 5, 20_000),                        # surface < 9 m²
        ligne("D", "Appartement", 40, 1.0),                          # prix symbolique
        ligne("E", "Maison", 100, 160_000, code_postal="87100"),     # doublon strict de E
        ligne("E", "Maison", 100, 160_000, code_postal="87100"),
        ligne("F", "Appartement", 40, 60_000, pieces=0),             # 0 pièce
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
    propre = pd.DataFrame({"annee": [2024] * 1000 + [2025] * 1000 + [2026] * 3})
    _, correspondance = regrouper_annees(propre)
    assert correspondance == {2024: 2024, 2025: 2025, 2026: 2025}


def test_reference_retiree():
    propre, _ = preparer(donnees())
    propre, _ = regrouper_annees(propre)
    X, _, refs = formater(propre, "Appartement")
    assert f"loc_{refs['localisation']}" not in X.columns
    assert f"an_{refs['annee']}" not in X.columns
