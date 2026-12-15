"""Génère un lot de test (format DVF) à partir des données réelles, pour démontrer le pipeline.

Principe : on tire au hasard des ventes réelles de la dernière année disponible, on les date
dans la période demandée et on applique une variation de prix. Les identifiants sont préfixés
par "SYN-" pour que ces ventes ne soient jamais confondues avec des ventes réelles.

Exemple :
    python scripts/generer_lot_synthetique.py --debut 2026-02-01 --fin 2026-03-31 \
        --ventes 2000 --variation 0.02
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config as cfg  # noqa: E402
from src.ingestion import filtrer_zone, telecharger_base  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--debut", required=True)
    parser.add_argument("--fin", required=True)
    parser.add_argument("--ventes", type=int, default=2000, help="nombre de ventes à générer")
    parser.add_argument("--variation", type=float, default=0.0, help="variation de prix, ex. 0.02 = +2 %%")
    parser.add_argument("--graine", type=int, default=0)
    args = parser.parse_args()
    rng = np.random.default_rng(args.graine)

    source = telecharger_base()[-1]                         # dernière année disponible
    df = filtrer_zone(pd.read_csv(source, dtype={c: str for c in cfg.CODES_TEXTE}, low_memory=False))
    ids = rng.choice(df["id_mutation"].unique(), size=args.ventes, replace=False)
    lot = df[df["id_mutation"].isin(ids)].copy()

    jours = pd.date_range(args.debut, args.fin, freq="D")
    nouvelle_date = {i: jours[rng.integers(len(jours))].date().isoformat() for i in ids}
    lot["date_mutation"] = lot["id_mutation"].map(nouvelle_date)
    lot["valeur_fonciere"] = (lot["valeur_fonciere"] * (1 + args.variation)).round(2)
    lot["id_mutation"] = "SYN-" + lot["id_mutation"]

    cfg.INCOMING.mkdir(parents=True, exist_ok=True)
    sortie = cfg.INCOMING / f"lot_synthetique_{cfg.ZONE.lower()}_{args.debut}_{args.fin}.csv"
    lot.to_csv(sortie, index=False)
    print(f"{len(lot)} lignes ({args.ventes} ventes) écrites dans {sortie}")


if __name__ == "__main__":
    main()
