"""
STEP 6 - Turn the map into civil engineering answers (guide Part I)

  1. Road exposure: kilometres of road in each flood class, by road type
     -> outputs/road_exposure.csv              (QGIS: Polygonize + Clip/Intersection + field calculator $length)
  2. Road-river crossings: every place where a main or district road crosses a
     mapped river, canal or stream. Each one is a bridge or culvert that must
     carry flood water. Priority A = big upstream catchment (>= 10 km2) AND in
     High / Very high land; B = High / Very high land; C = the rest.
     -> outputs/road_river_crossings.gpkg and .csv   (QGIS: Vector > Analysis Tools > Line Intersections)
  3. Site screening: for each candidate site in data/candidate_sites.csv, the
     flood class, approximate DEM level, distance to river and lake, and a screening action.
     The DEM level is a satellite value (EGM2008, error under 4 m): never use it for
     plinth or road design levels; those come from a survey to a benchmark.
     -> outputs/site_screening.csv            (QGIS: Sample raster values)

Road data: Overture Maps (release 2026-12-16), which redistributes OpenStreetMap roads.
Run:  python scripts/06_civil_checks.py
"""
from pathlib import Path
import csv

import numpy as np
import rasterio
import geopandas as gpd
import shapely
from shapely.geometry import box

KIT = Path(__file__).resolve().parent.parent
P = KIT / "data" / "processed"
RAW = KIT / "data" / "raw"
OUT = KIT / "outputs"

NAMES = ["Very low", "Low", "Moderate", "High", "Very high"]
ROAD_GROUPS = {"Major (motorway, trunk, primary)": ("motorway", "trunk", "primary"),
               "District (secondary, tertiary)": ("secondary", "tertiary"),
               "Local (residential, service, other)": ("residential", "living_street", "unclassified",
                                                       "service", "unknown")}
RIVER_CLASSES = ("river", "canal", "stream")
STEP_M = 10.0
CATCHMENT_A_KM2 = 10.0   # crossings draining at least this much land go first
MIN_ANGLE_DEG = 30.0     # a road must cut across the river at least this steeply to count
MERGE_M = 150.0          # points closer than this are one crossing
ACTIONS = {
    5: "Avoid for new building if any alternative exists. If not: site flood study, plinth above the "
       "highest recorded flood level, no basement, storm water detention.",
    4: "Build only after a site flood study: check 2015 and 2023 water levels with neighbours and the "
       "local body, raise plinth, no basement, on-site drainage.",
    3: "Normal design plus a check of local flood history and road level; design site drainage to the "
       "nearest storm drain.",
    2: "Normal practice; design site drainage.",
    1: "Normal practice; design site drainage.",
}


def read(path):
    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.crs


def sample(arr, tf, xs, ys):
    c = ((xs - tf.c) / tf.a).astype(int)
    r = ((ys - tf.f) / tf.e).astype(int)
    ok = (r >= 0) & (r < arr.shape[0]) & (c >= 0) & (c < arr.shape[1])
    out = np.zeros(len(xs), arr.dtype)
    out[ok] = arr[r[ok], c[ok]]
    return out


def on_bridge(parts, frac):
    """True where the fraction along the segment falls on a bridge/flyover part."""
    if not parts:
        return np.zeros(len(frac), bool)
    if parts == "all":
        return np.ones(len(frac), bool)
    out = np.zeros(len(frac), bool)
    for p in parts.split(";"):
        a, b = (float(x) for x in p.split("-"))
        out |= (frac >= a) & (frac <= b)
    return out


def road_exposure(roads, cls, tf):
    """Length of road by flood class, leaving out bridges and flyovers (Round 7):
    an elevated deck does not flood, even when the land under it does."""
    rows, bridge_km = [], 0.0
    for group, classes in ROAD_GROUPS.items():
        g = roads[roads["class"].isin(classes)]
        lengths = g.length.values
        n = np.maximum(np.ceil(lengths / STEP_M).astype(int), 1)
        idx = np.repeat(np.arange(len(g)), n)
        frac = (np.concatenate([np.arange(k) for k in n]) + 0.5) / np.repeat(n, n)
        pts = shapely.line_interpolate_point(g.geometry.values[idx], frac, normalized=True)
        xy = shapely.get_coordinates(pts)
        k = sample(cls, tf, xy[:, 0], xy[:, 1])
        seg_len = np.repeat(lengths / n, n) / 1000
        bridge = np.zeros(len(idx), bool)
        for j, parts in enumerate(g["bridge_parts"].fillna("").values):
            if parts:
                sel = idx == j
                bridge[sel] = on_bridge(parts, frac[sel])
        bridge_km += seg_len[bridge].sum()
        ground = ~bridge & (k > 0)
        km = [seg_len[ground & (k == c)].sum() for c in range(1, 6)]
        total = seg_len[ground].sum()
        rows.append([group, round(total, 1)] + [round(x, 1) for x in km] +
                    [round(100 * (km[3] + km[4]) / total, 1) if total else 0])
    print(f"bridges and flyovers left out of road exposure: {bridge_km:.1f} km")
    return rows


def direction(line, p, d=15.0):
    """Unit vector of a line near point p."""
    if line.geom_type.startswith("Multi"):
        line = min(line.geoms, key=lambda g: g.distance(p))
    t = line.project(p)
    a, b = line.interpolate(max(t - d, 0)), line.interpolate(min(t + d, line.length))
    v = np.array([b.x - a.x, b.y - a.y])
    n = np.linalg.norm(v)
    return v / n if n else v


def crossing_angle(road_line, water_line, p):
    c = abs(float(np.dot(direction(road_line, p), direction(water_line, p))))
    return float(np.degrees(np.arccos(min(c, 1.0))))


def crossings(roads, water, cls, tf):
    main = roads[roads["class"].isin(ROAD_GROUPS["Major (motorway, trunk, primary)"] +
                                     ROAD_GROUPS["District (secondary, tertiary)"])]
    riv = water[water["class"].isin(RIVER_CLASSES) & water.geom_type.isin(["LineString", "MultiLineString"])]
    pairs = gpd.sjoin(main[["class", "name", "geometry"]], riv[["class", "name", "geometry"]].rename(
        columns={"class": "water_class", "name": "water_name"}), predicate="intersects")
    recs = []
    for _, r in pairs.iterrows():
        inter = r.geometry.intersection(riv.loc[r["index_right"], "geometry"])
        for p in getattr(inter, "geoms", [inter]):
            if p.geom_type == "Point":
                recs.append({"road_class": r["class"], "road_name": r["name"],
                             "water_class": r["water_class"], "water_name": r["water_name"], "geometry": p,
                             "road_line": r.geometry, "water_line": riv.loc[r["index_right"], "geometry"]})
    pts = gpd.GeoDataFrame(recs, geometry="geometry", crs=roads.crs)
    pts["water_name"] = pts["water_name"].replace({"கூவம் ஆறு": "Cooum River (கூவம் ஆறு)"})
    n_raw = len(pts)
    # Round 2: a real crossing cuts across the river. Roads that run ALONG a river
    # (like an elevated expressway built over a river bank) touch it at shallow
    # angles again and again; drop crossings flatter than MIN_ANGLE_DEG.
    pts = pts[[crossing_angle(rl, wl, p) >= MIN_ANGLE_DEG
               for rl, wl, p in zip(pts.pop("road_line"), pts.pop("water_line"), pts.geometry)]]
    # one record per crossing: the two carriageways of a divided road, or the
    # two banks of a wide river, give several points; keep one per 150 m
    keep, kept = [], []
    for i, p in enumerate(pts.geometry):
        if all(p.distance(q) > MERGE_M for q in kept):
            keep.append(i)
            kept.append(p)
    pts = pts.iloc[keep].copy()
    print(f"crossings: {n_raw} raw intersections -> {len(pts)} after angle and duplicate checks")
    # flood class: worst class within 60 m (crossings sit on the river line itself)
    xs, ys = pts.geometry.x.values, pts.geometry.y.values
    worst = np.zeros(len(pts), "uint8")
    for dx in (-60, -30, 0, 30, 60):
        for dy in (-60, -30, 0, 30, 60):
            worst = np.maximum(worst, sample(cls, tf, xs + dx, ys + dy))
    pts["flood_class"] = [NAMES[k - 1] if k else "outside" for k in worst]
    # upstream catchment draining through the crossing (largest within 60 m), km2.
    # By the rational method (Q = C i A) the design flood a culvert must pass grows with A.
    acc, _, _ = read(P / "flow_accumulation.tif")
    big = np.zeros(len(pts))
    for dx in (-60, -30, 0, 30, 60):
        for dy in (-60, -30, 0, 30, 60):
            big = np.maximum(big, sample(acc, tf, xs + dx, ys + dy))
    pts["catchment_km2"] = np.round(big * tf.a ** 2 / 1e6, 1)
    # Round 7: on canals (flat, tidal, several outfalls) a DEM catchment says nothing
    # about design flow, so canal crossings are ranked by flood class only (at most B).
    natural = pts["water_class"].isin(["river", "stream"]).values
    pts.loc[~natural, "catchment_km2"] = np.nan
    pts["catchment_note"] = np.where(natural, "DEM catchment, at least this (cut at hydrology box edge; "
                                     "below controlled tanks the natural peak is reduced)",
                                     "canal: catchment not meaningful, check with drainage records")
    pts["priority"] = np.select(
        [natural & (worst >= 4) & (np.nan_to_num(pts["catchment_km2"].values) >= CATCHMENT_A_KM2), worst >= 4],
        ["A: large catchment in High/Very high land", "B: High/Very high land"], "C: routine")
    return pts.sort_values("catchment_km2", ascending=False)


def screening(dem, dist_r, dist_w, cls, tf, crs):
    from pyproj import Transformer
    to = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    rows = []
    with open(KIT / "data" / "candidate_sites.csv") as fh:
        for rec in csv.DictReader(fh):
            x, y = to.transform(float(rec["lon"]), float(rec["lat"]))
            xs, ys = np.array([x]), np.array([y])
            k = int(sample(cls, tf, xs, ys)[0])
            rows.append([rec["site"] + " (illustrative, locality centre)", NAMES[k - 1] if k else "outside",
                         round(float(sample(dem, tf, xs, ys)[0]), 1),
                         int(sample(dist_r, tf, xs, ys)[0]), int(sample(dist_w, tf, xs, ys)[0]),
                         ACTIONS.get(k, "Outside map")])
    return rows


def main():
    cls, tf, crs = read(OUT / "flood_susceptibility_class.tif")
    dem, _, _ = read(P / "dem_used_utm30.tif")
    dist_r, _, _ = read(P / "dist_rivers_m.tif")
    dist_w, _, _ = read(P / "dist_water_m.tif")
    extent = box(tf.c, tf.f + cls.shape[0] * tf.e, tf.c + cls.shape[1] * tf.a, tf.f)

    roads = gpd.read_file(RAW / "overture_roads_2026-12-16.gpkg").to_crs(crs)
    roads = roads[roads.intersects(extent)].copy()
    roads["geometry"] = roads.geometry.intersection(extent)
    water = gpd.read_file(RAW / "overture_water_2026-12-16.gpkg").to_crs(crs)
    water = water[water.intersects(extent)]

    rows = road_exposure(roads, cls, tf)
    with open(OUT / "road_exposure.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["road_group (centreline km; divided roads count once per direction)", "total_km"] + [f"{n}_km" for n in NAMES] + ["pct_high_or_very_high"])
        wr.writerows(rows)
    print("Road exposure (km):")
    for r in rows:
        print(f"  {r[0]:<38} total {r[1]:>7}   High+VH {r[5] + r[6]:>7.1f} km ({r[7]}%)")

    pts = crossings(roads, water, cls, tf)
    pts.to_file(OUT / "road_river_crossings.gpkg", driver="GPKG")
    pts.drop(columns="geometry").assign(
        lon=pts.to_crs(4326).geometry.x.round(5), lat=pts.to_crs(4326).geometry.y.round(5)
    ).sort_values(["priority", "catchment_km2"], ascending=[True, False]).to_csv(
        OUT / "road_river_crossings.csv", index=False)
    print(f"Road-river crossings on major/district roads: {len(pts)}")
    print(pts.groupby("priority").size().to_dict())
    print(pts.head(8)[["road_class", "road_name", "water_name", "catchment_km2", "flood_class"]].to_string())

    rows = screening(dem, dist_r, dist_w, cls, tf, crs)
    with open(OUT / "site_screening.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["site", "flood_class", "approx_dem_level_m_not_for_design", "dist_to_river_m",
                     "dist_to_lake_tank_m", "screening_action"])
        wr.writerows(rows)
    for r in rows:
        print(f"  {r[0]:<40} {r[1]:<10} DEM level ~{r[2]} m, river {r[3]} m, lake {r[4]} m")


if __name__ == "__main__":
    main()
