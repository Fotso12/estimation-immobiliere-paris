"""Étape 1 : ingestion des données (base DVF + lots archivés + nouveaux lots)."""
from pathlib import Path

import pandas as pd
import requests

from . import config as cfg


def telecharger_base():
    """Pour chaque fichier national de base : téléchargement, extraction de la zone étudiée,
    puis suppression du fichier national (volumineux). Renvoie la liste des extraits.

    Les extraits sont conservés dans data/raw/ (et dans le cache de GitHub Actions) :
    les exécutions suivantes ne retéléchargent rien.
    """
    cfg.DATA_RAW.mkdir(parents=True, exist_ok=True)
    extraits = []
    for nom, url in cfg.SOURCES_BASE.items():
        extrait = cfg.DATA_RAW / f"{cfg.ZONE.lower()}_{nom}.csv"
        if not extrait.exists():
            national = cfg.DATA_RAW / f"full-{nom}.csv.gz"
            with requests.get(url, stream=True, timeout=600) as r:
                r.raise_for_status()
                with open(national, "wb") as f:
                    for morceau in r.iter_content(1 << 20):
                        f.write(morceau)
            # Lecture par paquets : un fichier national contient plusieurs millions de lignes
            paquets = [filtrer_zone(p) for p in pd.read_csv(
                national, dtype={c: str for c in cfg.CODES_TEXTE}, low_memory=False, chunksize=200_000)]
            pd.concat(paquets, ignore_index=True).to_csv(extrait, index=False)
            national.unlink()
        extraits.append(extrait)
    return extraits


def convertir_numeriques(df):
    """Convertit les colonnes numériques en nombres (une valeur non numérique devient vide)."""
    df = df.copy()
    for col in cfg.COLONNES_NUMERIQUES:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def lire_dvf(chemin):
    """Lit un fichier au format DVF (csv ou csv.gz), codes en texte, date convertie."""
    df = pd.read_csv(chemin, dtype={c: str for c in cfg.CODES_TEXTE}, low_memory=False)
    df = convertir_numeriques(df)
    df["source"] = Path(chemin).name
    return df


def filtrer_zone(df):
    """Garde uniquement les lignes des communes de la zone étudiée (config.COMMUNES)."""
    return df[df["code_commune"].astype(str).isin(cfg.COMMUNES)]


def lister_lots(dossier):
    """Liste les fichiers de lots (csv ou csv.gz) d'un dossier, triés par nom."""
    return sorted(p for p in Path(dossier).glob("*.csv*") if p.is_file())


def charger_donnees():
    """Assemble base + lots archivés + nouveaux lots.

    Renvoie (df, nouveaux_lots) où nouveaux_lots est une liste de (chemin, DataFrame brut)
    destinée aux contrôles qualité.
    """
    morceaux = [lire_dvf(p) for p in telecharger_base()]        # extraits déjà limités à la zone
    morceaux += [lire_dvf(p) for p in lister_lots(cfg.ARCHIVE)]
    nouveaux = [(p, lire_dvf(p)) for p in lister_lots(cfg.INCOMING)]
    morceaux += [d for _, d in nouveaux]

    df = pd.concat(morceaux, ignore_index=True)
    df["date_mutation"] = pd.to_datetime(df["date_mutation"], errors="coerce")
    # Les doublons (y compris un lot qui recouvre des données déjà présentes) sont retirés
    # à l'étape de préparation, pour qu'ils apparaissent dans le journal de nettoyage
    return df, nouveaux
