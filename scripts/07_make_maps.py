"""
STEP 7 - Make the two reference maps (guide Part G)

  outputs/flood_susceptibility_map.png   the susceptibility classes, lakes/tanks,
                                         mapped rivers, and the 11 reported flood places
  outputs/civil_engineering_map.png      major roads and road-river crossings by priority
  (both also as PDF, for printing)
  outputs/project_one_pager.png / .pdf   one-page summary for a portfolio site or interview

Run:  python scripts/07_make_maps.py
"""
from pathlib import Path
import csv

import numpy as np
import rasterio
import geopandas as gpd
from shapely.geometry import box
from pyproj import Transformer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, FancyArrow, Rectangle

KIT = Path(__file__).resolve().parent.parent
P = KIT / "data" / "processed"
RAW = KIT / "data" / "raw"
OUT = KIT / "outputs"
NAMES = ["Very low", "Low", "Moderate", "High", "Very high"]
COLOURS = ["#1a9641", "#a6d96a", "#ffffbf", "#fdae61", "#d7191c"]
BLUE = "#2b83ba"
CREDITS = ("Data: Copernicus DEM GLO-30 (ESA/Airbus); ESA WorldCover 2021 v200; rivers, tanks and roads "
           "(c) OpenStreetMap contributors via Overture Maps 2026-12-16.\n"
           "A screening model for learning, not an official flood map. Reference map for the QGIS teaching kit.")


def furniture(ax, extent):
    x0, y0 = extent[0] + 1500, extent[2] + 1500
    for i in range(5):
        ax.add_patch(Rectangle((x0 + i * 1000, y0), 1000, 300, fc="black" if i % 2 == 0 else "white", ec="black"))
    ax.text(x0, y0 + 600, "0", ha="center", fontsize=8)
    ax.text(x0 + 5000, y0 + 600, "5 km", ha="center", fontsize=8)
    nx, ny = extent[0] + 2500, extent[3] - 5000
    ax.add_patch(FancyArrow(nx, ny, 0, 2000, width=350, head_width=1100, head_length=900, color="black"))
    ax.text(nx, ny + 3200, "N", ha="center", fontsize=12, fontweight="bold")
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_xlabel("Easting (m), WGS 84 / UTM zone 44N", fontsize=8)
    ax.set_ylabel("Northing (m)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.ticklabel_format(style="plain")
    ax.set_facecolor("#e8f1f8")


def main():
    with rasterio.open(OUT / "flood_susceptibility_class.tif") as src:
        cls, tf, crs = src.read(1), src.transform, src.crs
    water = rasterio.open(P / "water_bodies.tif").read(1)
    h, w = cls.shape
    extent = (tf.c, tf.c + w * tf.a, tf.f + h * tf.e, tf.f)
    frame = box(extent[0], extent[2], extent[1], extent[3])
    wat = gpd.read_file(RAW / "overture_water_2026-12-16.gpkg").to_crs(crs)
    rivers = wat[wat["class"].isin(["river", "canal", "stream"]) & wat.geom_type.str.contains("Line")].clip(frame)

    # ---------- Map 1: susceptibility
    fig, ax = plt.subplots(figsize=(9.5, 10.5))
    ax.imshow(np.ma.masked_where(cls == 0, cls), cmap=ListedColormap(COLOURS), vmin=0.5, vmax=5.5,
              extent=extent, interpolation="nearest")
    ax.imshow(np.ma.masked_where(water == 0, water), cmap=ListedColormap([BLUE]), extent=extent,
              interpolation="nearest")
    rivers.plot(ax=ax, color=BLUE, linewidth=0.7)
    to = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    with open(KIT / "data" / "flood_reports.csv") as fh:
        for rec in csv.DictReader(fh):
            x, y = to.transform(float(rec["lon"]), float(rec["lat"]))
            ax.plot(x, y, "^", ms=8, mfc="black", mec="white")
            ax.annotate(rec["name"], (x, y), xytext=(6, 4), textcoords="offset points", fontsize=8,
                        fontweight="bold", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    furniture(ax, extent)
    handles = [Patch(fc=c, ec="grey", label=n) for c, n in zip(COLOURS, NAMES)][::-1]
    handles += [Patch(fc=BLUE, label="Lakes, tanks, marsh"), Line2D([], [], color=BLUE, label="Rivers and canals"),
                Line2D([], [], marker="^", ls="", mfc="black", mec="white", ms=8,
                       label="Flooded in 2015 / 2023 (reports)")]
    ax.legend(handles=handles, title="Flood susceptibility", loc="lower right", fontsize=8,
              title_fontsize=9, framealpha=0.95)
    ax.set_title("Flood susceptibility, south Chennai (Tambaram to the coast)", fontsize=12, fontweight="bold")
    fig.text(0.01, 0.005, CREDITS, fontsize=6.5, va="bottom")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(OUT / "flood_susceptibility_map.png", dpi=200)
    fig.savefig(OUT / "flood_susceptibility_map.pdf")
    plt.close(fig)

    # ---------- Map 2: civil engineering view
    roads = gpd.read_file(RAW / "overture_roads_2026-12-16.gpkg").to_crs(crs).clip(frame)
    major = roads[roads["class"].isin(["motorway", "trunk", "primary"])]
    district = roads[roads["class"].isin(["secondary", "tertiary"])]
    pts = gpd.read_file(OUT / "road_river_crossings.gpkg")
    fig, ax = plt.subplots(figsize=(9.5, 10.5))
    ax.imshow(np.ma.masked_where(cls == 0, cls), cmap=ListedColormap(COLOURS), vmin=0.5, vmax=5.5,
              extent=extent, interpolation="nearest", alpha=0.45)
    rivers.plot(ax=ax, color=BLUE, linewidth=0.8)
    district.plot(ax=ax, color="#555555", linewidth=0.5)
    major.plot(ax=ax, color="black", linewidth=1.1)
    style = {"A": ("#7b0000", 55), "B": ("#f46d43", 30), "C": ("white", 18)}
    for key, (col, size) in style.items():
        sub = pts[pts["priority"].str.startswith(key)]
        sub.plot(ax=ax, color=col, edgecolor="black", linewidth=0.4, markersize=size, zorder=5)
    furniture(ax, extent)
    a_n = pts["priority"].str.startswith("A").sum()
    handles = [Line2D([], [], color="black", lw=1.5, label="Major road"),
               Line2D([], [], color="#555555", lw=0.8, label="District road"),
               Line2D([], [], color=BLUE, lw=1, label="River / canal"),
               Line2D([], [], marker="o", ls="", mfc="#7b0000", mec="black", ms=8,
                      label=f"Crossing, priority A ({a_n}): catchment >= 10 km2, High/VH land"),
               Line2D([], [], marker="o", ls="", mfc="#f46d43", mec="black", ms=6, label="Crossing, priority B"),
               Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=5, label="Crossing, routine")]
    ax.legend(handles=handles, loc="lower right", fontsize=8, framealpha=0.95,
              title="Bridges and culverts to check", title_fontsize=9)
    ax.set_title("Where roads cross rivers and canals in flood-prone land", fontsize=12, fontweight="bold")
    fig.text(0.01, 0.005, CREDITS, fontsize=6.5, va="bottom")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(OUT / "civil_engineering_map.png", dpi=200)
    fig.savefig(OUT / "civil_engineering_map.pdf")
    plt.close(fig)
    print("wrote outputs/flood_susceptibility_map.png/.pdf and outputs/civil_engineering_map.png/.pdf")
    one_pager(cls, water, extent, rivers, pts)


def table(name):
    with open(OUT / name) as fh:
        return [r for r in csv.reader(fh) if r]


def one_pager(cls, water, extent, rivers, pts):
    """A4 landscape summary built only from the output tables."""
    c = [r for r in table("class_area_summary.csv")[1:] if r[0].isdigit()]
    land = sum(float(r[2]) for r in c)
    built_hv = float(c[3][4]) + float(c[4][4])
    built = sum(float(r[4]) for r in c)
    v = {r[0]: r[1] for r in table("validation_summary.csv")[1:]}
    roads = table("road_exposure.csv")[1:]
    major_hv = float(roads[0][5]) + float(roads[0][6])
    n_a = int(pts["priority"].str.startswith("A").sum())
    top = pts[pts["priority"].str.startswith("A")].sort_values("catchment_km2", ascending=False)
    top_names = ", ".join(dict.fromkeys(n for n in top["road_name"].dropna().head(6)))

    fig = plt.figure(figsize=(11.69, 8.27))
    ax = fig.add_axes([0.03, 0.08, 0.47, 0.84])
    ax.imshow(np.ma.masked_where(cls == 0, cls), cmap=ListedColormap(COLOURS), vmin=0.5, vmax=5.5,
              extent=extent, interpolation="nearest")
    ax.imshow(np.ma.masked_where(water == 0, water), cmap=ListedColormap([BLUE]), extent=extent,
              interpolation="nearest")
    rivers.plot(ax=ax, color=BLUE, linewidth=0.5)
    sub = pts[pts["priority"].str.startswith("A")]
    sub.plot(ax=ax, color="black", markersize=10, zorder=5)
    ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3])
    ax.set_xticks([]); ax.set_yticks([])
    handles = [Patch(fc=col, ec="grey", label=n) for col, n in zip(COLOURS, NAMES)][::-1]
    handles += [Patch(fc=BLUE, label="Lakes, tanks, rivers"),
                Line2D([], [], marker="o", ls="", mfc="black", mec="black", ms=4, label="Priority A crossing")]
    ax.legend(handles=handles, loc="lower right", fontsize=7, framealpha=0.95)
    ax.set_title("Flood susceptibility, 30 m grid", fontsize=10)

    t = fig.add_axes([0.53, 0.05, 0.45, 0.9]); t.axis("off")
    y = 0.98
    def line(txt, size=9.5, weight="normal", gap=0.035, color="#222222"):
        nonlocal y
        t.text(0, y, txt, fontsize=size, fontweight=weight, va="top", wrap=True, color=color)
        y -= gap
    line("Flood-risk screening of south Chennai", 16, "bold", 0.045)
    line("for roads, drainage and site planning (QGIS)", 12, "normal", 0.06, "#444444")
    stats = [(f"{land:.0f} km\u00b2", "of land screened, Tambaram to the coast"),
             (f"{built_hv:.0f} km\u00b2", f"of built-up land in High / Very high ({100 * built_hv / built:.0f}%)"),
             (f"{major_hv:.0f} km", "of major road in High / Very high land"),
             (f"{n_a}", "bridges and culverts to inspect first"),
             (f"{float(v['lift']):.1f}x", "more likely: flooded places rated High / VH")]
    for big, small in stats:
        t.text(0, y, big, fontsize=17, fontweight="bold", va="top", color="#b2182b")
        t.text(0.30, y - 0.008, small, fontsize=9.5, va="top")
        y -= 0.062
    y -= 0.01
    line("Method", 11, "bold", 0.03)
    line("Weighted overlay (AHP) of ground elevation, distance to rivers and canals,\n"
         "distance to lakes and tanks, land cover and slope; building heights\n"
         "removed from the DEM; rivers and catchments from a larger hydrology area.", 9, gap=0.075)
    line("Tested against real floods", 11, "bold", 0.03)
    line(f"11 localities reported flooded in 2015 or 2023: {float(v['pct_report_circles_high_or_very_high']):.0f}% "
         f"of their land rated High/VH\nvs {float(v['pct_all_land_high_or_very_high']):.0f}% of all land. "
         "Catches the Velachery-Pallikaranai basin and the\nAdyar banks; misses suburbs flooded by river and tank "
         "overflow\n(needs a hydraulic model).", 9, gap=0.095)
    line("First crossings to inspect", 11, "bold", 0.03)
    line(top_names, 9, gap=0.06)
    line("Tools: QGIS, GRASS r.watershed. Data: Copernicus DEM GLO-30, ESA WorldCover 2021,\n"
         "(c) OpenStreetMap contributors via Overture Maps. Screening only, not an official flood map.",
         7.5, gap=0.04, color="#555555")
    line("S K Adhavan", 10, "bold", 0.03)
    fig.savefig(OUT / "project_one_pager.png", dpi=170)
    fig.savefig(OUT / "project_one_pager.pdf")
    plt.close(fig)
    print("wrote outputs/project_one_pager.png/.pdf")


if __name__ == "__main__":
    main()
