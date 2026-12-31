"""
STEP 5 - Test the map against real flood reports (guide Part H)

data/flood_reports.csv lists 11 localities that Wikipedia or news reports name
as flooded in the 2015 floods or Cyclone Michaung (Dec 2023). A locality is an
area, not a point, so we look at all land within 750 m of each locality's
centre (a "check circle").

Two numbers:
  * Lift: share of check-circle land in High + Very high, divided by the share
    of all land in High + Very high. Lift 2 = flooded places are twice as
    likely to be marked risky as land in general.
  * AUC: pick one cell from a check circle and one random land cell. AUC is
    the chance that the flooded-place cell has the higher score.
    0.5 = no better than guessing, 1.0 = perfect. Roughly: 0.6 to 0.7 is a
    modest result, above 0.7 good, above 0.8 strong.

Because reports only come from places where people live, AUC is also worked
out against BUILT-UP land only. That is the fairer test: "among built-up
areas, does the map pick out the ones that flooded?"

The same AUC is also worked out for each factor on its own, which shows
which factors carry the most information (used in Round 2 to check the weights).

Limits (say these in an interview): reports name places where people live and
journalists go, not every flooded field; locality centres are approximate;
and we have no list of places that stayed dry.

Run:  python scripts/05_validate.py
"""
from pathlib import Path
import csv

import numpy as np
import rasterio
from pyproj import Transformer

KIT = Path(__file__).resolve().parent.parent
P = KIT / "data" / "processed"
OUT = KIT / "outputs"
RADIUS_M = 750
NAMES = ["Very low", "Low", "Moderate", "High", "Very high"]
FACTORS = ["elevation", "dist_rivers", "dist_water", "landcover", "slope"]
# raw layers, and whether a LOWER value means MORE flood-prone
RAW_LAYERS = {"elevation (ground DEM)": ("dem_used_utm30.tif", True),
              "elevation (surface DEM)": ("dem_utm30.tif", True),
              "height above nearest river (HAND)": ("hand_m.tif", True),
              "distance to main river": ("dist_rivers_m.tif", True),
              "distance to lake/tank/marsh": ("dist_water_m.tif", True),
              "slope": ("slope_deg.tif", True)}


def read(path):
    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.crs


def auc(pos, allv):
    """Mann-Whitney AUC of positives against all land cells (ties count half)."""
    pos, allv = np.asarray(pos, float), np.asarray(allv, float)
    vals = np.concatenate([pos, allv])
    ranks = np.empty(len(vals))
    order = np.argsort(vals, kind="mergesort")
    sv = vals[order]
    # average ranks for ties
    _, inv, counts = np.unique(sv, return_inverse=True, return_counts=True)
    cum = np.cumsum(counts)
    avg = cum - (counts - 1) / 2
    ranks[order] = avg[inv]
    r_pos = ranks[:len(pos)].sum()
    return (r_pos - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(allv))


def main():
    cls, tf, crs = read(OUT / "flood_susceptibility_class.tif")
    score, _, _ = read(OUT / "flood_susceptibility_score.tif")
    lc, _, _ = read(P / "landcover_utm30.tif")
    land = (cls > 0) & ~np.isin(lc, (80, 90))
    to_utm = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    rr, cc = np.mgrid[0:cls.shape[0], 0:cls.shape[1]]
    xs, ys = tf.c + (cc + 0.5) * tf.a, tf.f + (rr + 0.5) * tf.e

    rows, in_any = [], np.zeros(cls.shape, bool)
    with open(KIT / "data" / "flood_reports.csv") as fh:
        for rec in csv.DictReader(fh):
            x, y = to_utm.transform(float(rec["lon"]), float(rec["lat"]))
            circle = ((xs - x) ** 2 + (ys - y) ** 2 <= RADIUS_M ** 2) & land
            in_any |= circle
            c = cls[circle]
            hv = 100 * np.isin(c, (4, 5)).mean()
            rows.append([rec["name"], rec["flooded_in"], int(circle.sum()), round(hv, 0),
                         round(float(score[circle].mean()), 2), NAMES[int(np.bincount(c).argmax()) - 1]])

    base = 100 * np.isin(cls[land], (4, 5)).mean()
    hv_all = 100 * np.isin(cls[in_any], (4, 5)).mean()
    a = auc(score[in_any], score[land])
    built = land & (lc == 50)
    a_b = auc(score[in_any & built], score[built])
    with open(OUT / "validation_localities.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["place", "flooded_in", "land_cells_checked", "pct_high_or_very_high",
                     "mean_score", "most_common_class"])
        wr.writerows(rows)
    print(f"{'place':<16}{'H+VH %':>8}{'score':>7}  most common")
    for r in rows:
        print(f"{r[0]:<16}{r[3]:>8}{r[4]:>7}  {r[5]}")
    print(f"\nall land: {base:.1f}% High+VH | report circles: {hv_all:.1f}% | lift {hv_all / base:.2f} | AUC {a:.3f} | AUC built-up only {a_b:.3f}")

    fac = []
    for f in FACTORS:
        s, _, _ = read(P / f"score_{f}.tif")
        fac.append([f, round(auc(s[in_any], s[land]), 3), round(auc(s[in_any & built], s[built]), 3)])
    print("single-factor AUC (all land / built-up only):", {f: (x, y) for f, x, y in fac})
    raw = []
    for label, (fname, lower_risky) in RAW_LAYERS.items():
        x, _, _ = read(P / fname)
        x = -x if lower_risky else x
        raw.append([label, round(auc(x[in_any], x[land]), 3), round(auc(x[in_any & built], x[built]), 3)])
    print("raw-layer AUC (all land / built-up only):")
    for label, x, y in raw:
        print(f"  {label:<36}{x:>7}{y:>7}")
    with open(OUT / "validation_raw_layers.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["layer", "auc_all_land", "auc_built_up_only"])
        wr.writerows(raw)

    # Round 2: is the result stable if the check circle changes size,
    # and does AHP beat simple equal weights?
    eq = sum(0.2 * read(P / f"score_{f}.tif")[0].astype("float32") for f in FACTORS)
    stab = []
    for rad in (500, 750, 1000):
        circ = np.zeros(cls.shape, bool)
        with open(KIT / "data" / "flood_reports.csv") as fh:
            for rec in csv.DictReader(fh):
                x, y = to_utm.transform(float(rec["lon"]), float(rec["lat"]))
                circ |= ((xs - x) ** 2 + (ys - y) ** 2 <= rad ** 2) & land
        stab.append([rad, round(auc(score[circ], score[land]), 3), round(auc(eq[circ], eq[land]), 3),
                     round(auc(score[circ & built], score[built]), 3), round(auc(eq[circ & built], eq[built]), 3),
                     round(np.isin(cls[circ], (4, 5)).mean() / np.isin(cls[land], (4, 5)).mean(), 2)])
    print("radius m | AUC AHP | AUC equal | AUC AHP built-up | AUC equal built-up | lift")
    for r_ in stab:
        print("  ", r_)
    with open(OUT / "validation_stability.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["circle_radius_m", "auc_ahp_all_land", "auc_equal_all_land",
                     "auc_ahp_built_up", "auc_equal_built_up", "lift_ahp"])
        wr.writerows(stab)

    with open(OUT / "validation_summary.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["measure", "value"])
        wr.writerow(["flood_report_localities", len(rows)])
        wr.writerow(["check_circle_radius_m", RADIUS_M])
        wr.writerow(["pct_all_land_high_or_very_high", round(base, 1)])
        wr.writerow(["pct_report_circles_high_or_very_high", round(hv_all, 1)])
        wr.writerow(["lift", round(hv_all / base, 2)])
        wr.writerow(["auc_combined_score", round(a, 3)])
        wr.writerow(["auc_combined_score_built_up_only", round(a_b, 3)])
        for f, v, vb in fac:
            wr.writerow([f"auc_{f}_alone", v])
            wr.writerow([f"auc_{f}_alone_built_up_only", vb])


if __name__ == "__main__":
    main()
