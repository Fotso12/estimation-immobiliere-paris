"""Étape 4 : construction et entraînement des modèles (régression linéaire, Ridge, Lasso)."""
from sklearn.linear_model import LassoCV, LinearRegression, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config as cfg

# Ordre = du plus simple au plus complexe (utilisé pour le choix du modèle)
NOMS = ["Régression linéaire", "Ridge (L2)", "Lasso (L1)"]


def construire_modeles():
    """Les 3 modèles, chacun précédé d'une standardisation (apprise sur le train uniquement)."""
    return {
        "Régression linéaire": make_pipeline(StandardScaler(), LinearRegression()),
        "Ridge (L2)": make_pipeline(StandardScaler(), RidgeCV(alphas=cfg.ALPHAS_RIDGE, cv=cfg.CV)),
        "Lasso (L1)": make_pipeline(StandardScaler(),
                                    LassoCV(alphas=cfg.ALPHAS_LASSO, cv=cfg.CV, max_iter=10_000,
                                            random_state=cfg.RANDOM_STATE)),
    }


def entrainer(X_train, y_train):
    """Entraîne les 3 modèles sur le même jeu d'entraînement."""
    modeles = construire_modeles()
    for modele in modeles.values():
        modele.fit(X_train, y_train)
    return modeles


def parametres(modeles):
    """Alphas retenus et nombre de variables éliminées par le Lasso."""
    ridge, lasso = modeles["Ridge (L2)"][-1], modeles["Lasso (L1)"][-1]
    return {"alpha_ridge": float(ridge.alpha_), "alpha_lasso": float(lasso.alpha_),
            "variables_eliminees_lasso": int((lasso.coef_ == 0).sum())}
