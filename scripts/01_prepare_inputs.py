"""
STEP 1 - Prepare the inputs (guide Part B, steps B2 to B6)

Two areas are used:
  * the MAP area: what the final map shows (south Chennai, Tambaram to the coast)
  * the HYDROLOGY area: a bigger box around it. Water reaching south Chennai
    starts further west (around Chembarambakkam and the Tambaram-Mudichur belt),
    so the drainage network must be worked out on the bigger box, otherwise the
    rivers near the map's west edge look smaller than they are.

What it does
  1. Joins the four Copernicus DEM tiles into one elevation layer.
  2. Reprojects it from degrees (EPSG:4326) to metres (UTM 44N, EPSG:32644),
     30 m cells, for both areas. Both grids line up exactly (corners on multiples of 30 m).
  3. Puts ESA WorldCover land cover on the same grids (most common 10 m class per 30 m cell).
  4. Removes the sea (Bay of Bengal): the water patch touching the east edge.

Run from the kit folder:  python scripts/01_prepare_inputs.py
"""
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from scipy import ndimage

KIT = Path(__file__).resolve().parent.parent
RAW = KIT / "data" / "raw"
OUT = KIT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

MAP_BBOX = (80.04, 12.85, 80.30, 13.10)     # west, south, east, north (degrees)
HYDRO_BBOX = (79.85, 12.75, 80.32, 13.20)
CRS = "EPSG:32644"
RES = 30.0

DEM_TILES = sorted(RAW.glob("Copernicus_DSM_COG_10_N1*_00_E0*_00_DEM.tif"))
LANDCOVER = RAW / "WorldCover_2021_Chennai_clip.tif"


def grid(bbox):
    w, s, e, n = transform_bounds("EPSG:4326", CRS, *bbox, densify_pts=21)
    w, s = np.floor(w / RES) * RES, np.floor(s / RES) * RES
    e, n = np.ceil(e / RES) * RES, np.ceil(n / RES) * RES
    return from_origin(w, n, RES, RES), int((e - w) / RES), int((n - s) / RES)


def write(path, arr, transform, dtype, nodata):
    profile = dict(driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                   dtype=dtype, crs=CRS, transform=transform, nodata=nodata,
                   compress="deflate", tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(arr.astype(dtype), 1)
    print("wrote", path.relative_to(KIT))


def window_of(map_tf, hyd_tf):
    """Row/column offset of the map grid inside the hydrology grid."""
    col = int(round((map_tf.c - hyd_tf.c) / RES))
    row = int(round((hyd_tf.f - map_tf.f) / RES))
    return row, col


def main():
    assert len(DEM_TILES) == 4, f"expected 4 DEM tiles in data/raw, found {len(DEM_TILES)}"
    h_tf, h_w, h_h = grid(HYDRO_BBOX)
    m_tf, m_w, m_h = grid(MAP_BBOX)
    r0, c0 = window_of(m_tf, h_tf)

    srcs = [rasterio.open(p) for p in DEM_TILES]
    b = HYDRO_BBOX
    mosaic, mosaic_tf = merge(srcs, bounds=(b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02))
    dem = np.full((h_h, h_w), np.nan, dtype="float32")
    reproject(mosaic[0], dem, src_transform=mosaic_tf, src_crs="EPSG:4326",
              dst_transform=h_tf, dst_crs=CRS, resampling=Resampling.bilinear)
    for s in srcs:
        s.close()

    lc = np.zeros((h_h, h_w), dtype="uint8")
    with rasterio.open(LANDCOVER) as src:
        reproject(rasterio.band(src, 1), lc, dst_transform=h_tf, dst_crs=CRS,
                  resampling=Resampling.mode)

    # Sea = the water (class 80) patch that touches the east edge, plus the beach next to it
    water = lc == 80
    labels, _ = ndimage.label(water)
    sea_ids = np.unique(labels[:, -1])
    sea = np.isin(labels, sea_ids[sea_ids > 0])
    sea = ndimage.binary_dilation(sea, iterations=2) & (water | (lc == 60))
    land = ~sea & np.isfinite(dem) & (lc > 0)

    write(OUT / "hydro_dem_utm30.tif", np.where(land, dem, -9999), h_tf, "float32", -9999)
    write(OUT / "hydro_landcover_utm30.tif", np.where(land, lc, 0), h_tf, "uint8", 0)

    sl = (slice(r0, r0 + m_h), slice(c0, c0 + m_w))
    study = land[sl]
    write(OUT / "dem_utm30.tif", np.where(study, dem[sl], -9999), m_tf, "float32", -9999)
    write(OUT / "landcover_utm30.tif", np.where(study, lc[sl], 0), m_tf, "uint8", 0)
    write(OUT / "study_mask.tif", study.astype("uint8"), m_tf, "uint8", 0)

    # study-area polygon (land part of the map box), handy for clipping in QGIS
    import geopandas as gpd
    from rasterio import features
    from shapely.geometry import shape
    from shapely.ops import unary_union
    polys = [shape(g) for g, v in features.shapes(study.astype("uint8"), mask=study, transform=m_tf) if v == 1]
    gpd.GeoDataFrame({"name": ["south Chennai map area (land)"]}, geometry=[unary_union(polys)],
                     crs=CRS).to_file(OUT / "study_area.gpkg", driver="GPKG")
    hpolys = [shape(g) for g, v in features.shapes(land.astype("uint8"), mask=land, transform=h_tf) if v == 1]
    gpd.GeoDataFrame({"name": ["hydrology area (land, sea removed)"]}, geometry=[unary_union(hpolys)],
                     crs=CRS).to_file(OUT / "hydro_study_area.gpkg", driver="GPKG")
    print("wrote data/processed/study_area.gpkg and hydro_study_area.gpkg")

    d = dem[sl][study]
    print(f"hydrology grid {h_w} x {h_h}; map grid {m_w} x {m_h} at row {r0}, col {c0}")
    print(f"map area {study.sum() * RES * RES / 1e6:.1f} km2")
    print("map extent (QGIS 'xmin,xmax,ymin,ymax'):",
          f"{m_tf.c:.0f},{m_tf.c + m_w * RES:.0f},{m_tf.f - m_h * RES:.0f},{m_tf.f:.0f}")
    print("hydrology extent:", f"{h_tf.c:.0f},{h_tf.c + h_w * RES:.0f},{h_tf.f - h_h * RES:.0f},{h_tf.f:.0f}")
    print("map elevation m: p10 %.1f, p50 %.1f, p90 %.1f" % tuple(np.percentile(d, [10, 50, 90])))


if __name__ == "__main__":
    main()
