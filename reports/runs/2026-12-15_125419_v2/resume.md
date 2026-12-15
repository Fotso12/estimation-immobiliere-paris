# Run du pipeline : v2

- Date : 2026-12-15T12:54:29  |  Durée : 10 s
- Période des données : 2021-01-04 → 2026-01-02
- Lots intégrés : dvf_75_2026-01-01_2026-01-02.csv
- **Décision : en_production** (R² 0.8460 >= 0.8460 - 0.01 (version en production v1) : acceptée.)

| Type | Ventes | Modèle retenu | R² | MAE (€) | Erreur médiane | Critères |
|---|---|---|---|---|---|---|
| Appartement | 142,736 | Régression linéaire | 0.846 | 105,252 | 12.7 % | atteints |
| Maison | 660 | Régression linéaire | 0.795 | 577,606 | 18.9 % | atteints |

**Avant / après (appartements)** : version v1 → v2

| | R² | MAE (€) | Erreur médiane |
|---|---|---|---|
| v1 | 0.846 | 105,252 | 12.7 % |
| v2 | 0.846 | 105,252 | 12.7 % |
