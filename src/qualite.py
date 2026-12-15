"""Étape 2 : contrôles qualité.

- Contrôles BLOQUANTS sur chaque nouveau lot : si l'un échoue, le pipeline s'arrête
  et le lot reste dans data/incoming/ pour correction.
- Bilan NON BLOQUANT sur l'ensemble des données (pour le rapport).
"""
from datetime import date

import pandas as pd

from . import config as cfg


def verifier_lot(df, nom):
    """Contrôles bloquants d'un nouveau lot. Renvoie (lot_valide, rapport)."""
    controles = []

    def ajouter(nom_controle, ok, detail):
        controles.append({"controle": nom_controle, "ok": bool(ok), "detail": detail})

    # 1) Schéma : toutes les colonnes DVF doivent être présentes
    manquantes = sorted(set(cfg.COLONNES_DVF) - set(df.columns))
    ajouter("Schéma DVF complet", not manquantes,
            "OK" if not manquantes else f"colonnes manquantes : {manquantes}")

    if not manquantes:
        # 2) Zone : toutes les lignes doivent appartenir aux communes étudiées
        hors_zone = (~df["code_commune"].astype(str).isin(cfg.COMMUNES)).sum()
        ajouter(f"Zone = {cfg.ZONE} (communes {', '.join(cfg.COMMUNES)})", hors_zone == 0,
                f"{hors_zone} ligne(s) hors zone")

        # 3) Dates valides et dans la période
        dates = pd.to_datetime(df["date_mutation"], errors="coerce")
        invalides = dates.isna().sum()
        hors_periode = ((dates < pd.Timestamp(f"{cfg.ANNEE_DEBUT}-01-01"))
                        | (dates > pd.Timestamp(date.today()))).sum()
        ajouter("Dates lisibles", invalides == 0, f"{invalides} date(s) illisible(s)")
        ajouter("Dates dans la période", hors_periode == 0,
                f"{hors_periode} date(s) avant {cfg.ANNEE_DEBUT} ou dans le futur")

        # 4) Prix manquants sur les ventes
        ventes = df[df["nature_mutation"] == "Vente"]
        part = ventes["valeur_fonciere"].isna().mean() if len(ventes) else 0.0
        ajouter(f"Prix manquants <= {cfg.MAX_PRIX_MANQUANTS_LOT:.0%}",
                part <= cfg.MAX_PRIX_MANQUANTS_LOT, f"{part:.1%} de prix manquants")

        # 5) Lot non vide
        ajouter("Lot non vide", len(df) > 0, f"{len(df)} ligne(s)")

    valide = all(c["ok"] for c in controles)
    return valide, {"lot": nom, "valide": valide, "lignes": int(len(df)), "controles": controles}


def bilan_global(df):
    """Indicateurs qualité non bloquants sur les lignes de vente de logements."""
    logements = df[(df["nature_mutation"] == "Vente") & df["type_local"].isin(cfg.TYPES)]
    n = max(len(logements), 1)
    prix_m2 = logements["valeur_fonciere"] / logements["surface_reelle_bati"]
    return {
        "lignes_totales": int(len(df)),
        "lignes_vente_logements": int(len(logements)),
        "periode": [str(df["date_mutation"].min().date()), str(df["date_mutation"].max().date())],
        "part_prix_manquants": round(logements["valeur_fonciere"].isna().sum() / n, 4),
        "part_doublons_stricts": round(df.drop(columns="source").duplicated().sum() / max(len(df), 1), 4),
        "part_prix_inferieur_seuil": round((logements["valeur_fonciere"] < cfg.PRIX_MIN).sum() / n, 4),
        "part_prix_m2_hors_bornes": round((~prix_m2.between(cfg.PRIX_M2_MIN, cfg.PRIX_M2_MAX)).sum() / n, 4),
        "repartition_localisation": logements[cfg.VARIABLE_LOCALISATION].astype(str).value_counts().to_dict(),
    }
