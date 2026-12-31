"""
STEP 2 - Make the factor layers (guide Part C)

Worked out on the big HYDROLOGY grid, then cut to the MAP grid:

  slope_deg.tif        slope in degrees                       (QGIS: Raster > Analysis > Slope)
  dem_used_utm30.tif   the (ground) elevation used by every factor
  rivers.tif           main rivers and canals from the DEM    (QGIS: GRASS r.watershed + Raster calculator)
  dist_rivers_m.tif    distance to nearest main river/canal   (QGIS: Proximity)
  hand_m.tif           Height Above Nearest Drainage: tested in Round 1 and NOT used in the
                       final score (see CRITIQUE_LOG.md); kept so you can repeat the test
  dist_water_m.tif     distance to nearest lake/tank/marsh, m (QGIS: Proximity)

HAND, in plain words: for every cell, find the nearest drainage line and ask
"how many metres above that drain is this cell?". 0.5 m above a drain floods
easily; 12 m above does not, whatever the absolute height above sea level.

Drainage lines: water flows downhill to the lowest neighbour (flow direction),
and cells that collect water from at least 25 km2 upstream (flow accumulation)
are treated as main rivers and canals. Known water from WorldCover is "burned" 5 m into the
DEM first so the computed drains follow the real Adyar river, canals and lakes.

Ground DEM option: Copernicus DEM is a SURFACE model (it includes buildings).
With DEM_VERSION = "ground" the script first estimates the ground in built-up
cells by taking the lowest value in a 150 m window and then smoothing it (a simple version of
the filters used to strip buildings from surface models). Script
05_validate.py tests which version matches real flood reports better.

Run:  python scripts/02_terrain_and_water.py  [surface|ground]  [mapped|dem]
"""
from pathlib import Path
import sys

import numpy as np
import rasterio
import geopandas as gpd
from rasterio import features
from scipy import ndimage
from pysheds.grid import Grid

# pysheds still calls np.in1d, which NumPy 2 removed; point it at np.isin
if not hasattr(np, "in1d"):
    np.in1d = np.isin

KIT = Path(__file__).resolve().parent.parent
P = KIT / "data" / "processed"

DEM_VERSION = sys.argv[1] if len(sys.argv) > 1 else "ground"    # chosen in Round 1, see CRITIQUE_LOG.md
RIVER_SOURCE = sys.argv[2] if len(sys.argv) > 2 else "mapped"  # chosen in Round 1, see CRITIQUE_LOG.md
GROUND_WINDOW = 5           # cells (5 x 30 m = 150 m)
BURN_DEPTH_M = 5.0
STREAM_AREA_KM2 = 25.0    # main rivers and canals only (Round 1: 1 km2 lines were mostly DEM noise in the city)
WATER_CLASSES = (80, 90)    # WorldCover: permanent water, herbaceous wetland
OVERTURE_WATER = KIT / "data" / "raw" / "overture_water_2026-12-16.gpkg"
RIVER_CLASSES = ("river", "canal", "stream")              # mapped main channels (storm drains left out)
TANK_SUBTYPES = ("lake", "reservoir", "pond")             # mapped lakes, tanks (eris) and ponds
MIN_WATER_HA = 2.0          # Round 2: smaller ponds drew false "High" rings, so they are left out


def read(name):
    with rasterio.open(P / name) as src:
        return src.read(1), src.profile


def write(name, arr, profile, dtype, nodata):
    prof = profile.copy()
    prof.update(dtype=dtype, nodata=nodata)
    with rasterio.open(P / name, "w", **prof) as dst:
        dst.write(arr.astype(dtype), 1)
    print("wrote data/processed/" + name)


def mapped_water(prof):
    """Rasterise Overture (OpenStreetMap) rivers/canals and lakes/tanks onto the grid."""
    g = gpd.read_file(OVERTURE_WATER).to_crs(prof["crs"])
    shape = (prof["height"], prof["width"])
    rivers = g[g["class"].isin(RIVER_CLASSES) | (g["subtype"] == "river")]
    tanks = g[g["subtype"].isin(TANK_SUBTYPES) & g.geom_type.isin(["Polygon", "MultiPolygon"])]
    r = features.rasterize(((geom, 1) for geom in rivers.geometry), out_shape=shape,
                           transform=prof["transform"], all_touched=True, dtype="uint8")
    t = features.rasterize(((geom, 1) for geom in tanks.geometry), out_shape=shape,
                           transform=prof["transform"], all_touched=False, dtype="uint8")
    return r.astype(bool), t.astype(bool)


def ground_dem(dem, land, lc):
    """In BUILT-UP cells only: lowest value in a 150 m window, then a 150 m average.
    This strips most building height. Other cells keep the DEM value, so hills
    such as St. Thomas Mount are not shaved down (Round 2 fix)."""
    z = np.where(land, dem, np.inf)
    low = ndimage.minimum_filter(z, size=GROUND_WINDOW, mode="nearest")
    low = np.where(np.isfinite(low), low, dem)
    low = ndimage.uniform_filter(np.where(land, low, np.nanmean(dem[land])), size=GROUND_WINDOW)
    return np.where(lc == 50, np.minimum(low, dem), dem)


def slope_deg(z, res):
    kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]) / (8 * res)
    ky = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]]) / (8 * res)
    return np.degrees(np.arctan(np.hypot(ndimage.convolve(z, kx, mode="nearest"),
                                         ndimage.convolve(z, ky, mode="nearest"))))


def main():
    hdem, hprof = read("hydro_dem_utm30.tif")
    hlc, _ = read("hydro_landcover_utm30.tif")
    _, mprof = read("study_mask.tif")
    mask = read("study_mask.tif")[0] == 1
    res = hprof["transform"].a
    land = hdem > -9999
    r0 = int(round((hprof["transform"].f - mprof["transform"].f) / res))
    c0 = int(round((mprof["transform"].c - hprof["transform"].c) / res))
    sl = (slice(r0, r0 + mprof["height"]), slice(c0, c0 + mprof["width"]))

    z = np.where(land, hdem, np.nan)
    if DEM_VERSION == "ground":
        z = np.where(land, ground_dem(hdem, land, hlc), np.nan)
    print("DEM version:", DEM_VERSION)
    zf = np.where(land, z, np.nanmean(z))

    # C1. Slope
    write("slope_deg.tif", np.where(mask, slope_deg(zf, res)[sl], -9999), mprof, "float32", -9999)

    # C2. Lakes, tanks and marsh: WorldCover water/marsh plus mapped lakes, tanks and ponds
    mapped_rivers, mapped_tanks = mapped_water(hprof)
    water = (np.isin(hlc, WATER_CLASSES) | mapped_tanks) & land
    lab, n = ndimage.label(water)
    sizes_ha = ndimage.sum(water, lab, index=np.arange(1, n + 1)) * res * res / 1e4
    keep = np.concatenate([[False], sizes_ha >= MIN_WATER_HA])
    print(f"water bodies: {n} patches, {int((sizes_ha >= MIN_WATER_HA).sum())} kept (>= {MIN_WATER_HA} ha)")
    water = keep[lab]

    # C3. Main rivers and canals
    #   "mapped": OpenStreetMap rivers, canals and streams (via Overture), the default
    #   "dem":    worked out from the DEM with flow accumulation (Round 1 test, kept for comparison)
    burned = np.where(land, np.where(water | mapped_rivers, zf - BURN_DEPTH_M, zf), -9999)
    write("hydro_dem_burned.tif", burned, hprof, "float32", -9999)
    g = Grid.from_raster(str(P / "hydro_dem_burned.tif"))
    d = g.read_raster(str(P / "hydro_dem_burned.tif"))
    d = g.resolve_flats(g.fill_depressions(g.fill_pits(d)))
    acc = np.asarray(g.accumulation(g.flowdir(d)))
    if RIVER_SOURCE == "mapped":
        streams = mapped_rivers & land
    else:
        streams = (acc >= STREAM_AREA_KM2 * 1e6 / res ** 2) & land
    print("river source:", RIVER_SOURCE)

    # C4. HAND: height above the elevation of the nearest river cell
    dist, (ir, ic) = ndimage.distance_transform_edt(~streams, return_indices=True)
    hand = np.clip(zf - zf[ir, ic], 0, None)

    # C5. Distance to lakes, tanks and marsh
    dist_w = ndimage.distance_transform_edt(~water) * res

    write("water_bodies.tif", water[sl].astype("uint8"), mprof, "uint8", 0)
    write("flow_accumulation.tif", np.where(mask, acc[sl], -1), mprof, "float32", -1)
    write("rivers.tif", streams[sl].astype("uint8"), mprof, "uint8", 0)
    write("hand_m.tif", np.where(mask, hand[sl], -9999), mprof, "float32", -9999)
    write("dist_rivers_m.tif", np.where(mask, dist[sl] * res, -9999), mprof, "float32", -9999)
    write("dist_water_m.tif", np.where(mask, dist_w[sl], -9999), mprof, "float32", -9999)
    write("dem_used_utm30.tif", np.where(mask, zf[sl], -9999), mprof, "float32", -9999)

    s = streams[sl] & mask
    print(f"main rivers/canals in map area: ~{s.sum() * res / 1000:.0f} km")
    for nm, a in [("HAND m", hand[sl]), ("dist rivers m", dist[sl] * res), ("elevation m", zf[sl]), ("dist water m", dist_w[sl])]:
        print(nm, "p10/p50/p90:", np.percentile(a[mask], [10, 50, 90]).round(1))


if __name__ == "__main__":
    main()
