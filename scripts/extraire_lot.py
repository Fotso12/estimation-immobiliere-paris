"""Extrait un nouveau lot (un département, une période) d'un fichier DVF national.

Exemple (ventes de Paris du 01/01/2026 au 02/01/2026) :
    python scripts/extraire_lot.py --source dvf_france_2026.csv.gz \
        --debut 2026-01-01 --fin 2026-01-02

Le lot est écrit dans data/incoming/ : le pousser sur GitHub déclenche le pipeline.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config as cfg  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", required=True, help="fichier DVF national (csv ou csv.gz)")
    parser.add_argument("--debut", required=True, help="date de début incluse, AAAA-MM-JJ")
    parser.add_argument("--fin", required=True, help="date de fin incluse, AAAA-MM-JJ")
    parser.add_argument("--departement", default=cfg.DEPARTEMENT)
    args = parser.parse_args()

    morceaux = []
    # Lecture par paquets : le fichier national contient plusieurs millions de lignes
    for paquet in pd.read_csv(args.source, dtype={c: str for c in cfg.CODES_TEXTE},
                              low_memory=False, chunksize=200_000):
        garde = ((paquet["code_departement"].astype(str).str.zfill(2) == args.departement)
                 & paquet["date_mutation"].between(args.debut, args.fin))
        morceaux.append(paquet[garde])
    lot = pd.concat(morceaux, ignore_index=True)

    cfg.INCOMING.mkdir(parents=True, exist_ok=True)
    sortie = cfg.INCOMING / f"dvf_{args.departement}_{args.debut}_{args.fin}.csv"
    lot.to_csv(sortie, index=False)
    print(f"{len(lot)} lignes ({lot['id_mutation'].nunique()} ventes) écrites dans {sortie}")


if __name__ == "__main__":
    main()
