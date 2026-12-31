"""
STEP 3 - Decide how much each factor matters, with AHP (guide Part D)

AHP (Analytic Hierarchy Process) turns "A matters more than B" judgements
into weights that add up to 1, and checks that the judgements are not
contradicting each other (the consistency ratio, CR, should be below 0.10).

Scale used in the table below (Saaty scale):
  1 = equally important, 2 = slightly more, 3 = moderately more,
  4 = moderately-to-strongly more, 5 = strongly more
  The reverse comparison is the reciprocal (1/2, 1/3 ...).

Reading the table: row "hand", column "slope" = 3 means
"elevation is moderately more important than slope for flooding here".

You can do the same calculation in Excel: see guide Part D.
Run:  python scripts/03_ahp_weights.py
"""
from pathlib import Path
import csv

import numpy as np

KIT = Path(__file__).resolve().parent.parent
OUT = KIT / "outputs"
OUT.mkdir(exist_ok=True)

FACTORS = ["elevation", "dist_rivers", "dist_water", "landcover", "slope"]

# upper triangle of the pairwise table (row factor compared with column factor).
# Reasoning (Round 1): south Chennai floods where the ground is low, next to the
# main rivers/canals, and next to lakes and tanks that overflow. Slope is weak
# in a city this flat because the DEM's error (about 4 m) is bigger than most slopes.
JUDGEMENTS = {
    ("elevation", "dist_rivers"): 2,
    ("elevation", "dist_water"): 2,
    ("elevation", "landcover"): 3,
    ("elevation", "slope"): 5,
    ("dist_rivers", "dist_water"): 1,
    ("dist_rivers", "landcover"): 2,
    ("dist_rivers", "slope"): 4,
    ("dist_water", "landcover"): 2,
    ("dist_water", "slope"): 4,
    ("landcover", "slope"): 2,
}

# Saaty's random index for n = 1..10
RANDOM_INDEX = [0, 0, 0.58, 0.90, 1.12, 1.24, 1.32, 1.41, 1.45, 1.49]


def ahp(factors, judgements):
    n = len(factors)
    m = np.ones((n, n))
    for (a, b), v in judgements.items():
        i, j = factors.index(a), factors.index(b)
        m[i, j], m[j, i] = v, 1.0 / v
    # Simple, Excel-friendly method: normalise each column, then average each row
    w = (m / m.sum(axis=0)).mean(axis=1)
    lam_max = float(((m @ w) / w).mean())
    ci = (lam_max - n) / (n - 1)
    cr = ci / RANDOM_INDEX[n - 1]
    return m, w, lam_max, ci, cr


def main():
    m, w, lam, ci, cr = ahp(FACTORS, JUDGEMENTS)
    print("Pairwise table:")
    print(" " * 14 + "".join(f"{f[:12]:>13}" for f in FACTORS))
    for f, row in zip(FACTORS, m):
        print(f"{f:<14}" + "".join(f"{v:>13.2f}" for v in row))
    print("\nWeights:")
    for f, v in zip(FACTORS, w):
        print(f"  {f:<14} {v:.3f}")
    print(f"\nlambda_max = {lam:.3f}, CI = {ci:.3f}, CR = {cr:.3f} "
          f"({'OK, below 0.10' if cr < 0.10 else 'too high, revise judgements'})")

    with open(OUT / "ahp_weights.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["factor", "weight"])
        for f, v in zip(FACTORS, w):
            wr.writerow([f, round(float(v), 3)])
        wr.writerow([])
        wr.writerow(["lambda_max", round(lam, 3)])
        wr.writerow(["consistency_ratio", round(cr, 3)])
    with open(OUT / "ahp_pairwise_matrix.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow([""] + FACTORS)
        for f, row in zip(FACTORS, m):
            wr.writerow([f] + [round(float(v), 3) for v in row])
    print("wrote outputs/ahp_weights.csv and outputs/ahp_pairwise_matrix.csv")


if __name__ == "__main__":
    main()
