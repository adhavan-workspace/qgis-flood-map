"""
STEP 4 - Score each factor 1 to 5, combine them, and classify (guide Parts E and F)

Every factor becomes a score from 1 (very low flood susceptibility) to 5
(very high) with the tables below (QGIS: "Reclassify by table"). Then the
scores are added using the AHP weights, rounded to 2 decimals so the QGIS
Raster calculator gives exactly the same answer:

  score = w1*elevation + w2*dist_rivers + w3*dist_water + w4*landcover + w5*slope

The score (1.0 to 5.0) is cut into 5 equal classes:
  1 Very low (1.0-1.8)  2 Low (1.8-2.6)  3 Moderate (2.6-3.4)  4 High (3.4-4.2)  5 Very high (4.2-5.0)

Area statistics count LAND only: lakes, tanks and the marsh (WorldCover 80, 90)
are shown on the map but left out of the "% of land" figures, because they are
water anyway.

Run:  python scripts/04_reclassify_and_overlay.py
"""
from pathlib import Path
import csv

import numpy as np
import rasterio

KIT = Path(__file__).resolve().parent.parent
P = KIT / "data" / "processed"
OUT = KIT / "outputs"
OUT.mkdir(exist_ok=True)

FACTORS = ["elevation", "dist_rivers", "dist_water", "landcover", "slope"]
# (upper limit, score): a value below the first limit gets the first score, and so on
RULES = {
    "elevation":    ("dem_used_utm30.tif", [(5, 5), (10, 4), (15, 3), (25, 2), (np.inf, 1)]),      # metres
    "slope":        ("slope_deg.tif",      [(1, 5), (2, 4), (4, 3), (8, 2), (np.inf, 1)]),        # degrees
    "dist_rivers":  ("dist_rivers_m.tif",  [(250, 5), (750, 4), (1500, 3), (3000, 2), (np.inf, 1)]),
    "dist_water":   ("dist_water_m.tif",   [(100, 5), (300, 4), (600, 3), (1200, 2), (np.inf, 1)]),
}
LANDCOVER_SCORE = {80: 5, 90: 5,   # water, marsh
                   50: 4,          # built-up: roofs and roads shed water fast
                   40: 3, 60: 3,   # cropland (paddy), bare ground
                   20: 2, 30: 2,   # shrubs, grassland
                   10: 1}          # trees
CLASS_NAMES = ["Very low", "Low", "Moderate", "High", "Very high"]
BREAKS = [1.8, 2.6, 3.4, 4.2]


def read(name):
    with rasterio.open(P / name) as src:
        return src.read(1), src.profile


def reclass(values, rules):
    out = np.zeros(values.shape, dtype="uint8")
    lower = -np.inf
    for upper, score in rules:
        out[(values >= lower) & (values < upper)] = score
        lower = upper
    return out


def load_weights(path=OUT / "ahp_weights.csv"):
    w = {}
    with open(path) as fh:
        for row in csv.reader(fh):
            if len(row) == 2 and row[0] in FACTORS:
                w[row[0]] = round(float(row[1]), 2)
    assert abs(sum(w.values()) - 1) < 1e-9, w
    return w


def factor_scores():
    lc, _ = read("landcover_utm30.tif")
    scores = {name: reclass(read(f)[0], rules) for name, (f, rules) in RULES.items()}
    s = np.zeros(lc.shape, "uint8")
    for k, v in LANDCOVER_SCORE.items():
        s[lc == k] = v
    scores["landcover"] = s
    return scores


def classify(score):
    return (np.digitize(score, BREAKS) + 1).astype("uint8")


def overlay(scores, w):
    return sum(w[k] * scores[k].astype("float32") for k in FACTORS)


def main():
    mask = read("study_mask.tif")[0] == 1
    lc, prof = read("landcover_utm30.tif")
    cell_km2 = prof["transform"].a ** 2 / 1e6
    scores = factor_scores()

    p8 = prof.copy()
    p8.update(dtype="uint8", nodata=0)
    for name, s in scores.items():
        with rasterio.open(P / f"score_{name}.tif", "w", **p8) as dst:
            dst.write(np.where(mask, s, 0).astype("uint8"), 1)

    w = load_weights()
    print("weights used:", w)
    total = overlay(scores, w)
    classes = np.where(mask, classify(total), 0).astype("uint8")
    pf = prof.copy()
    pf.update(dtype="float32", nodata=-9999)
    with rasterio.open(OUT / "flood_susceptibility_score.tif", "w", **pf) as dst:
        dst.write(np.where(mask, total, -9999).astype("float32"), 1)
    with rasterio.open(OUT / "flood_susceptibility_class.tif", "w", **p8) as dst:
        dst.write(classes, 1)

    land = mask & ~np.isin(lc, (80, 90))
    built = land & (lc == 50)
    rows = []
    for c, nm in enumerate(CLASS_NAMES, start=1):
        sel = (classes == c) & land
        rows.append([c, nm, round(sel.sum() * cell_km2, 1), round(100 * sel.sum() / land.sum(), 1),
                     round((sel & built).sum() * cell_km2, 1)])
    water_km2 = round((mask & ~land).sum() * cell_km2, 1)
    with open(OUT / "class_area_summary.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["class", "name", "land_km2", "percent_of_land", "built_up_km2"])
        wr.writerows(rows)
        wr.writerow([])
        wr.writerow(["lakes_tanks_marsh_km2_excluded", water_km2])
    print(f"land {land.sum() * cell_km2:.1f} km2 (plus {water_km2} km2 lakes/tanks/marsh, excluded)")
    for r in rows:
        print(f"  {r[1]:<10}{r[2]:>8} km2 {r[3]:>6}%  built-up {r[4]} km2")
    hb = sum(r[4] for r in rows[3:])
    print(f"built-up land in High + Very high: {hb:.1f} of {built.sum() * cell_km2:.1f} km2 "
          f"({100 * hb / (built.sum() * cell_km2):.0f}%)")

    # Round 7: what each class means on the ground
    dem, _ = read("dem_used_utm30.tif")
    dr, _ = read("dist_rivers_m.tif")
    dw, _ = read("dist_water_m.tif")
    prof_rows = []
    for c, nm in enumerate(CLASS_NAMES, start=1):
        sel = (classes == c) & land
        prof_rows.append([nm, round(float(np.median(dem[sel])), 1), int(np.median(dr[sel])),
                          int(np.median(dw[sel])), round(100 * (sel & built).sum() / sel.sum())])
    with open(OUT / "class_profile.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["class", "median_ground_level_m", "median_dist_to_river_m", "median_dist_to_lake_tank_m",
                     "pct_built_up"])
        wr.writerows(prof_rows)
    for r in prof_rows:
        print("  profile", r)

    eq = classify(overlay(scores, {k: 0.2 for k in FACTORS}))
    same = (eq == classes)[land].mean() * 100
    within1 = (np.abs(eq.astype(int) - classes.astype(int)) <= 1)[land].mean() * 100
    print(f"equal-weights check: {same:.0f}% same class, {within1:.0f}% within one class")
    with open(OUT / "sensitivity_check.txt", "w") as fh:
        fh.write("AHP-weighted map vs a map with equal weights (0.2 each), land cells only.\n")
        fh.write(f"Same class: {same:.1f}%\nWithin one class: {within1:.1f}%\n")


if __name__ == "__main__":
    main()
