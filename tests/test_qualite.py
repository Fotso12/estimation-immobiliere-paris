"""Tests des contrôles qualité."""
import pandas as pd

from src import config as cfg
from src.qualite import verifier_lot


def lot_valide():
    ligne = {c: None for c in cfg.COLONNES_DVF}
    ligne.update({"id_mutation": "2026-1", "date_mutation": "2026-01-02", "nature_mutation": "Vente",
                  "valeur_fonciere": 150_000.0, "code_departement": cfg.DEPARTEMENT,
                  "code_commune": cfg.COMMUNES[0], "code_postal": "87000"})
    return pd.DataFrame([ligne])


def test_lot_conforme_accepte():
    valide, _ = verifier_lot(lot_valide(), "test")
    assert valide


def test_colonne_manquante_rejetee():
    valide, rapport = verifier_lot(lot_valide().drop(columns="valeur_fonciere"), "test")
    assert not valide
    assert "valeur_fonciere" in rapport["controles"][0]["detail"]


def test_autre_commune_rejetee():
    lot = lot_valide()
    lot["code_commune"] = "87154"                 # une autre commune de la Haute-Vienne
    assert not verifier_lot(lot, "test")[0]


def test_date_hors_periode_rejetee():
    lot = lot_valide()
    lot["date_mutation"] = f"{cfg.ANNEE_DEBUT - 2}-05-01"
    assert not verifier_lot(lot, "test")[0]


def test_prix_manquants_rejetes():
    lot = pd.concat([lot_valide()] * 10, ignore_index=True)
    lot.loc[:4, "valeur_fonciere"] = None          # 50 % de prix manquants
    assert not verifier_lot(lot, "test")[0]
