"""Orchestrateur : enchaîne les 6 étapes du pipeline.

Usage :  python -m src.pipeline
Code de sortie : 0 si le run est allé au bout, 1 si un contrôle qualité bloquant a échoué.
"""
import json
import os
import shutil
import sys
import time
from datetime import datetime

import zlib

import joblib
import pandas as pd

from . import config as cfg
from .evaluation import (choisir_modele, criteres, decider, ecrire_registre, evaluer,
                         lire_registre, version_en_production)
from .ingestion import charger_donnees
from .modelisation import entrainer, parametres
from .preparation import formater, preparer, regrouper_annees
from .qualite import bilan_global, verifier_lot


def log(message):
    print(f"[{datetime.now():%H:%M:%S}] {message}", flush=True)


def ecrire_json(chemin, contenu):
    chemin.write_text(json.dumps(contenu, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def est_dans_test(id_mutation):
    """Découpage train / test STABLE : chaque vente est affectée selon une empreinte de son
    identifiant. Une vente reste donc dans le même jeu d'un run à l'autre, et les nouvelles
    ventes s'ajoutent sans bouleverser le découpage : les versions restent comparables."""
    seuil = int(cfg.TEST_SIZE * 1000)
    return id_mutation.map(lambda i: zlib.crc32(str(i).encode()) % 1000 < seuil)


def main():
    debut = time.time()
    if not cfg.SEUILS_VALIDES:
        log(f"ARRÊT : les seuils de nettoyage de la zone {cfg.ZONE} ne sont pas encore validés "
            "(SEUILS_VALIDES = False dans src/config.py). Les fixer à partir de l'analyse "
            "exploratoire du notebook, puis passer SEUILS_VALIDES à True.")
        return 1
    registre = lire_registre()
    version = f"v{len(registre) + 1}"
    dossier_run = cfg.RUNS / f"{datetime.now():%Y-%m-%d_%H%M%S}_{version}"
    dossier_run.mkdir(parents=True, exist_ok=True)
    log(f"Démarrage du pipeline, version candidate {version}")

    # 1) Ingestion -------------------------------------------------------------------------------
    log("Étape 1/6 : ingestion")
    df, nouveaux_lots = charger_donnees()
    log(f"  {len(df):,} lignes chargées, {len(nouveaux_lots)} nouveau(x) lot(s) : "
        f"{[p.name for p, _ in nouveaux_lots]}")

    # 2) Qualité -----------------------------------------------------------------------------------
    log("Étape 2/6 : contrôles qualité")
    rapports_lots, lots_valides = [], True
    for chemin, lot in nouveaux_lots:
        valide, rapport = verifier_lot(lot, chemin.name)
        rapports_lots.append(rapport)
        lots_valides &= valide
        log(f"  Lot {chemin.name} : {'VALIDE' if valide else 'REJETÉ'}")
        for c in rapport["controles"]:
            log(f"    [{'OK' if c['ok'] else 'ÉCHEC'}] {c['controle']} : {c['detail']}")
    qualite = {"lots": rapports_lots, "bilan_global": bilan_global(df)}
    ecrire_json(dossier_run / "qualite.json", qualite)
    if not lots_valides:
        log("ARRÊT : un contrôle qualité bloquant a échoué. Le lot reste dans data/incoming/.")
        (dossier_run / "resume.md").write_text(
            f"# Run {version} : arrêté\n\nUn contrôle qualité bloquant a échoué. "
            f"Détail dans `qualite.json`.\n", encoding="utf-8")
        dossier_run.rename(dossier_run.with_name(dossier_run.name + "_echec_qualite"))
        return 1

    # 3) Préparation -------------------------------------------------------------------------------
    log("Étape 3/6 : préparation")
    propre, journal = preparer(df)
    propre, correspondance_annees = regrouper_annees(propre)
    journal.to_csv(dossier_run / "journal_nettoyage.csv", index=False)
    for _, ligne in journal.iterrows():
        log(f"  {ligne['etape']:55s} {ligne['lignes']:>9,}")

    # 4) Modélisation et 5) évaluation, par type de bien -------------------------------------------
    log("Étapes 4-5/6 : modélisation et évaluation")
    benchmark, resume_types, artefacts = [], {}, {}
    for type_bien in cfg.TYPES:
        sous = propre[propre["type_local"] == type_bien]
        X, y, refs = formater(sous, type_bien)
        test = est_dans_test(sous["id_mutation"])
        X_tr, X_te, y_tr, y_te = X[~test], X[test], y[~test], y[test]
        modeles = entrainer(X_tr, y_tr)
        resultats = evaluer(modeles, sous.loc[X_tr.index], sous.loc[X_te.index], X_te, y_te)
        retenu = choisir_modele(resultats)
        valide, detail = criteres(resultats, retenu)
        for nom, m in resultats.items():
            benchmark.append({"type": type_bien, "modele": nom, **m})
        resume_types[type_bien] = {
            "n_ventes": int(len(sous)), "n_train": int(len(X_tr)), "n_test": int(len(X_te)),
            "modele_retenu": retenu, "criteres_atteints": valide, "detail_criteres": detail,
            "metriques": resultats[retenu], **parametres(modeles), "variables": list(X.columns),
            "references": refs,
        }
        artefacts[type_bien] = modeles[retenu]
        m = resultats[retenu]
        log(f"  {type_bien:12s} {len(sous):>7,} ventes | retenu : {retenu} | R² = {m['R2']:.3f} | "
            f"erreur médiane = {m['erreur_mediane_pct']:.1f} % | critères : {'OK' if valide else 'NON'}")
    pd.DataFrame(benchmark).to_csv(dossier_run / "benchmark.csv", index=False)

    # 6) Décision et versionnement -----------------------------------------------------------------
    log("Étape 6/6 : décision et versionnement")
    production = version_en_production(registre)
    accepte, motif = decider(resume_types["Appartement"]["metriques"]["R2"], production)
    log(f"  {motif}")

    dossier_modele = cfg.MODELS / version
    dossier_modele.mkdir(parents=True, exist_ok=True)
    for type_bien, modele in artefacts.items():
        joblib.dump(modele, dossier_modele / f"model_{type_bien.lower()}.joblib")
    periode = [str(propre["date_mutation"].min().date()), str(propre["date_mutation"].max().date())]
    lots_integres = sorted({p.name for p in cfg.ARCHIVE.glob("*.csv*")}
                           | {p.name for p, _ in nouveaux_lots})
    metadata = {
        "version": version, "date": datetime.now().isoformat(timespec="seconds"),
        "zone": {"nom": cfg.ZONE, "departement": cfg.DEPARTEMENT, "communes": cfg.COMMUNES,
                 "localisation": cfg.VARIABLE_LOCALISATION},
        "seuils": {"prix_min": cfg.PRIX_MIN, "surface_min": cfg.SURFACE_MIN,
                   "pieces_min": cfg.PIECES_MIN, "prix_m2": [cfg.PRIX_M2_MIN, cfg.PRIX_M2_MAX]},
        "statut": "en_production" if accepte else "rejete", "motif": motif,
        "periode": periode, "lots_integres": lots_integres,
        "regroupement_annees": correspondance_annees, "types": resume_types,
    }
    ecrire_json(dossier_modele / "metadata.json", metadata)

    if accepte and production is not None:
        production["statut"] = "archive"
    registre.append({
        "version": version, "date": metadata["date"], "zone": cfg.ZONE, "statut": metadata["statut"],
        "periode": periode, "n_ventes": int(len(propre)), "lots_integres": lots_integres,
        "metriques_appartement": resume_types["Appartement"]["metriques"],
        "metriques_maison": resume_types["Maison"]["metriques"],
        "maison_validee": resume_types["Maison"]["criteres_atteints"], "motif": motif,
    })
    ecrire_registre(registre)

    # Les lots valides sont intégrés (archivés), que le modèle soit accepté ou non
    cfg.ARCHIVE.mkdir(parents=True, exist_ok=True)
    for chemin, _ in nouveaux_lots:
        shutil.move(str(chemin), cfg.ARCHIVE / chemin.name)

    duree = time.time() - debut
    resume = rediger_resume(version, metadata, production, motif, duree)
    (dossier_run / "resume.md").write_text(resume, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):          # affichage dans l'onglet Actions de GitHub
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(resume)
    log(f"Terminé en {duree:.0f} s. Rapport : {dossier_run.relative_to(cfg.RACINE)}")
    return 0


def rediger_resume(version, metadata, production, motif, duree):
    """Résumé lisible du run (Markdown)."""
    lignes = [f"# Run du pipeline : {version} ({metadata['zone']['nom']})", "",
              f"- Date : {metadata['date']}  |  Durée : {duree:.0f} s",
              f"- Période des données : {metadata['periode'][0]} → {metadata['periode'][1]}",
              f"- Lots intégrés : {', '.join(metadata['lots_integres']) or 'aucun'}",
              f"- **Décision : {metadata['statut']}** ({motif})", "",
              "| Type | Ventes | Modèle retenu | R² | MAE (€) | Erreur médiane | Critères |",
              "|---|---|---|---|---|---|---|"]
    for type_bien, r in metadata["types"].items():
        m = r["metriques"]
        lignes.append(f"| {type_bien} | {r['n_ventes']:,} | {r['modele_retenu']} | {m['R2']:.3f} | "
                      f"{m['MAE']:,.0f} | {m['erreur_mediane_pct']:.1f} % | "
                      f"{'atteints' if r['criteres_atteints'] else 'non atteints'} |")
    if production is not None:
        p = production["metriques_appartement"]
        n = metadata["types"]["Appartement"]["metriques"]
        lignes += ["", f"**Avant / après (appartements)** : version {production['version']} → {version}", "",
                   "| | R² | MAE (€) | Erreur médiane |", "|---|---|---|---|",
                   f"| {production['version']} | {p['R2']:.3f} | {p['MAE']:,.0f} | {p['erreur_mediane_pct']:.1f} % |",
                   f"| {version} | {n['R2']:.3f} | {n['MAE']:,.0f} | {n['erreur_mediane_pct']:.1f} % |"]
    return "\n".join(lignes) + "\n"


if __name__ == "__main__":
    sys.exit(main())
