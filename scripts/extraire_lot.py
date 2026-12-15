"""Extrait un nouveau lot (zone étudiée, période) d'un fichier DVF national.

Exemple (toutes les ventes de Limoges disponibles en 2026) :
    python scripts/extraire_lot.py --source full-2026-s1.csv.gz --debut 2026-01-01 --fin 2026-12-31

Par défaut, les communes de la zone sont celles de src/config.py (COMMUNES).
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
    parser.add_argument("--source", required=True, help="fichier DVF national ou départemental (csv ou csv.gz)")
    parser.add_argument("--debut", required=True, help="date de début incluse, AAAA-MM-JJ")
    parser.add_argument("--fin", required=True, help="date de fin incluse, AAAA-MM-JJ")
    parser.add_argument("--communes", nargs="+", default=cfg.COMMUNES, help="codes INSEE des communes")
    args = parser.parse_args()

    morceaux = []
    # Lecture par paquets : le fichier national contient plusieurs millions de lignes
    for paquet in pd.read_csv(args.source, dtype={c: str for c in cfg.CODES_TEXTE},
                              low_memory=False, chunksize=200_000):
        garde = (paquet["code_commune"].astype(str).isin(args.communes)
                 & paquet["date_mutation"].between(args.debut, args.fin))
        morceaux.append(paquet[garde])
    lot = pd.concat(morceaux, ignore_index=True)

    cfg.INCOMING.mkdir(parents=True, exist_ok=True)
    debut, fin = lot["date_mutation"].min(), lot["date_mutation"].max()
    sortie = cfg.INCOMING / f"dvf_{cfg.ZONE.lower()}_{debut}_{fin}.csv"
    lot.to_csv(sortie, index=False)
    print(f"{len(lot)} lignes ({lot['id_mutation'].nunique()} ventes), du {debut} au {fin}")
    print(f"Codes postaux : {sorted(lot['code_postal'].dropna().unique())}")
    print(f"Écrit dans {sortie}")


if __name__ == "__main__":
    main()
