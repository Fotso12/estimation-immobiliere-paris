"""Tests de l'évaluation : métriques, choix du modèle, critères de réussite, règle d'acceptation."""
import pandas as pd
import pytest

from src import config as cfg
from src.evaluation import choisir_modele, criteres, decider, metriques, referentiel_naif
from src.modelisation import NOMS


def resultats(rmse_lineaire, rmse_ridge, rmse_lasso, r2=0.80, erreur=15.0, mae=10_000, mae_naif=20_000):
    """Résultats fictifs pour les 3 modèles et la référence naïve."""
    res = {"Référence naïve": {"MAE": mae_naif, "RMSE": 1.0, "R2": 0.5, "erreur_mediane_pct": 30.0}}
    for nom, rmse in zip(NOMS, [rmse_lineaire, rmse_ridge, rmse_lasso]):
        res[nom] = {"MAE": mae, "RMSE": rmse, "R2": r2, "erreur_mediane_pct": erreur}
    return res


# --- Métriques ------------------------------------------------------------------------------------
def test_metriques_prediction_parfaite():
    m = metriques([100_000, 200_000, 300_000], [100_000, 200_000, 300_000])
    assert m["MAE"] == 0 and m["RMSE"] == 0 and m["R2"] == 1 and m["erreur_mediane_pct"] == 0


def test_erreur_mediane_en_pourcentage():
    m = metriques([100_000, 200_000, 400_000], [110_000, 180_000, 400_000])   # 10 %, 10 %, 0 %
    assert m["erreur_mediane_pct"] == pytest.approx(10.0)


# --- Référence naïve ------------------------------------------------------------------------------
def test_referentiel_naif_prix_m2_par_localisation():
    train = pd.DataFrame({"localisation": ["87000", "87000", "87100"],
                          "valeur_fonciere": [100_000, 120_000, 150_000],
                          "surface_reelle_bati": [50, 50, 100]})        # 2 000, 2 400 et 1 500 €/m²
    test = pd.DataFrame({"localisation": ["87000", "87100", "87280"],
                         "surface_reelle_bati": [10, 10, 10]})
    estimation = referentiel_naif(train, test)
    assert list(estimation) == [22_000, 15_000, 20_000]                # 87280 absent : médiane globale


# --- Choix du modèle ------------------------------------------------------------------------------
def test_modele_simple_retenu_si_gain_insuffisant():
    assert choisir_modele(resultats(100.0, 99.5, 99.6)) == NOMS[0]      # gain de 0,5 % < 1 %


def test_modele_complexe_retenu_si_gain_suffisant():
    assert choisir_modele(resultats(100.0, 98.0, 99.5)) == "Ridge (L2)"  # gain de 2 %


def test_lasso_retenu_s_il_ameliore_ridge():
    assert choisir_modele(resultats(100.0, 98.0, 96.0)) == "Lasso (L1)"


# --- Critères de réussite -------------------------------------------------------------------------
def test_criteres_tous_respectes():
    reussite, detail = criteres(resultats(100, 100, 100), NOMS[0])
    assert reussite and all(detail.values())


def test_critere_r2_insuffisant():
    reussite, detail = criteres(resultats(100, 100, 100, r2=cfg.R2_MIN - 0.01), NOMS[0])
    assert not reussite and not detail["R2_min"]


def test_critere_reference_naive_non_battue():
    reussite, detail = criteres(resultats(100, 100, 100, mae=25_000, mae_naif=20_000), NOMS[0])
    assert not reussite and not detail["bat_reference_naive"]


# --- Règle d'acceptation d'une nouvelle version ---------------------------------------------------
def production(r2):
    return {"version": "v1", "metriques_appartement": {"R2": r2}}


def test_premiere_version_acceptee():
    assert decider(0.50, None)[0]


def test_version_acceptee_dans_la_tolerance():
    assert decider(0.80 - cfg.TOLERANCE_R2 / 2, production(0.80))[0]


def test_version_rejetee_hors_tolerance():
    assert not decider(0.80 - 2 * cfg.TOLERANCE_R2, production(0.80))[0]
