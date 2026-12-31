"""
STEP 0 - Download the raw data (guide Part B). The kit already contains it,
so you only need this to rebuild data/raw/ from nothing.

  * Copernicus DEM GLO-30: four 1-degree tiles (N12/N13 x E079/E080), about 110 MB
  * ESA WorldCover 2021 v200: only the part we need is streamed and clipped
  * Overture Maps roads (release 2026-12-16), which redistributes OpenStreetMap roads

Run:  python scripts/00_download_data.py
"""
from pathlib import Path
import os
import urllib.request

import rasterio
from rasterio.windows import from_bounds

KIT = Path(__file__).resolve().parent.parent
RAW = KIT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_10_{t}_00_{e}_00_DEM/Copernicus_DSM_COG_10_{t}_00_{e}_00_DEM.tif")
WORLDCOVER_URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                  "ESA_WorldCover_10m_2021_v200_N12E078_Map.tif")
WC_BOX = (79.80, 12.70, 80.35, 13.25)          # a little wider than the hydrology box
ROADS_BOX = (80.04, 12.85, 80.30, 13.10)       # the map box
OVERTURE = "overturemaps-us-west-2/release/2026-12-16.0/theme=transportation/type=segment/"


def dem_tiles():
    for t in ("N12", "N13"):
        for e in ("E079", "E080"):
            url = DEM_URL.format(t=t, e=e)
            out = RAW / url.rsplit("/", 1)[1]
            if not out.exists():
                print("downloading", out.name)
                urllib.request.urlretrieve(url, out)


def worldcover():
    out = RAW / "WorldCover_2021_Chennai_clip.tif"
    with rasterio.open("/vsicurl/" + WORLDCOVER_URL) as src:
        win = from_bounds(*WC_BOX, transform=src.transform)
        arr = src.read(1, window=win)
        prof = src.profile
        prof.update(height=arr.shape[0], width=arr.shape[1], transform=src.window_transform(win),
                    compress="deflate", tiled=True, blockxsize=512, blockysize=512)
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(arr, 1)
    print("wrote", out.name)


def bridge_parts(flags):
    """Which part of a road segment is a bridge or flyover, as 'start-end;...' fractions,
    'all' for the whole segment, or '' for none (Overture road_flags 'is_bridge')."""
    parts = []
    for f in flags or []:
        if "is_bridge" in (f.get("values") or []):
            b = f.get("between")
            if not b:
                return "all"
            parts.append(f"{b[0]:.4f}-{b[1]:.4f}")
    return ";".join(parts)


def roads():
    import pyarrow.fs as pafs
    import pyarrow.dataset as ds
    import geopandas as gpd
    import shapely
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    kw = {"proxy_options": proxy} if proxy else {}
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", **kw)
    d = ds.dataset(OVERTURE, filesystem=fs, format="parquet")
    w, s, e, n = ROADS_BOX
    flt = ((ds.field("bbox", "xmin") < e) & (ds.field("bbox", "xmax") > w) &
           (ds.field("bbox", "ymin") < n) & (ds.field("bbox", "ymax") > s) &
           (ds.field("subtype") == "road"))
    tb = d.to_table(filter=flt, columns=["id", "class", "names", "road_flags", "geometry"])
    names = [(x or {}).get("primary") if x else None for x in tb.column("names").to_pylist()]
    g = gpd.GeoDataFrame({"id": tb.column("id").to_pylist(), "class": tb.column("class").to_pylist(),
                          "name": names,
                          "bridge_parts": [bridge_parts(f) for f in tb.column("road_flags").to_pylist()]},
                         geometry=shapely.from_wkb(tb.column("geometry").to_pylist()), crs="EPSG:4326")
    out = RAW / "overture_roads_2026-12-16.gpkg"
    g.to_file(out, driver="GPKG")
    print("wrote", out.name, len(g), "road segments")


if __name__ == "__main__":
    dem_tiles()
    worldcover()
    roads()
