"""Étape 5 : évaluation, choix du modèle et comparaison avec la version en production."""
import json

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from . import config as cfg
from .modelisation import NOMS


def metriques(prix_reel, prix_predit):
    """Métriques du protocole de test, calculées en euros."""
    prix_reel, prix_predit = np.asarray(prix_reel), np.asarray(prix_predit)
    return {
        "MAE": float(mean_absolute_error(prix_reel, prix_predit)),
        "RMSE": float(np.sqrt(mean_squared_error(prix_reel, prix_predit))),
        "R2": float(r2_score(prix_reel, prix_predit)),
        "erreur_mediane_pct": float(np.median(np.abs(prix_predit - prix_reel) / prix_reel) * 100),
    }


def referentiel_naif(train, test):
    """Prix au m² médian de l'arrondissement (train) x surface du bien."""
    prix_m2 = train["valeur_fonciere"] / train["surface_reelle_bati"]
    mediane = prix_m2.groupby(train["arrondissement"]).median()
    m2 = test["arrondissement"].map(mediane).fillna(prix_m2.median())
    return m2 * test["surface_reelle_bati"]


def evaluer(modeles, train, test, X_test, y_test):
    """Évalue la référence naïve et les 3 modèles sur le jeu de test."""
    prix_reel = np.exp(y_test)
    resultats = {"Référence naïve": metriques(prix_reel, referentiel_naif(train, test))}
    for nom, modele in modeles.items():
        resultats[nom] = metriques(prix_reel, np.exp(modele.predict(X_test)))
    return resultats


def choisir_modele(resultats):
    """Le plus simple, sauf si un modèle plus complexe réduit le RMSE d'au moins GAIN_MIN_COMPLEXITE."""
    retenu = NOMS[0]
    for nom in NOMS[1:]:
        if resultats[nom]["RMSE"] < resultats[retenu]["RMSE"] * (1 - cfg.GAIN_MIN_COMPLEXITE):
            retenu = nom
    return retenu


def criteres(resultats, retenu):
    """Critères de réussite de la phase 1 pour le modèle retenu."""
    m, naif = resultats[retenu], resultats["Référence naïve"]
    detail = {
        "R2_min": m["R2"] >= cfg.R2_MIN,
        "erreur_mediane_max": m["erreur_mediane_pct"] <= cfg.ERREUR_MEDIANE_MAX,
        "bat_reference_naive": m["MAE"] < naif["MAE"],
    }
    return all(detail.values()), detail


def lire_registre():
    if cfg.REGISTRE.exists():
        return json.loads(cfg.REGISTRE.read_text(encoding="utf-8"))
    return []


def ecrire_registre(registre):
    cfg.REGISTRE.parent.mkdir(parents=True, exist_ok=True)
    cfg.REGISTRE.write_text(json.dumps(registre, indent=2, ensure_ascii=False), encoding="utf-8")


def version_en_production(registre):
    for entree in reversed(registre):
        if entree["statut"] == "en_production":
            return entree
    return None


def decider(r2_nouveau, production):
    """Règle d'acceptation : R² Appartement >= R² en production - TOLERANCE_R2."""
    if production is None:
        return True, "Première version : acceptée."
    r2_prod = production["metriques_appartement"]["R2"]
    if r2_nouveau >= r2_prod - cfg.TOLERANCE_R2:
        return True, (f"R² {r2_nouveau:.4f} >= {r2_prod:.4f} - {cfg.TOLERANCE_R2} "
                      f"(version en production {production['version']}) : acceptée.")
    return False, (f"R² {r2_nouveau:.4f} < {r2_prod:.4f} - {cfg.TOLERANCE_R2} "
                   f"(version en production {production['version']}) : rejetée.")
