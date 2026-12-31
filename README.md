# GIS flood susceptibility map (south Chennai)

> Part of [Adhavan S K's portfolio](https://adhavan-workspace.github.io/) · [Project page](https://adhavan-workspace.github.io/qgis-flood-map/)

| | |
|---|---|
| **What it is** | A flood susceptibility map of 661 km² of south Chennai built in QGIS by weighted overlay with AHP weights, tested against places flooded in 2015 and 2023, with road, river-crossing and site checks for civil engineers |
| **Tools** | QGIS 3.34 LTR or newer (free). Python 3 with `scripts/requirements.txt` for the scripted version |
| **Start here** | `GUIDE.html` (open in a browser) or `GUIDE.md` |
| **How to rerun** | `pip install -r scripts/requirements.txt`, then `python scripts/00_download_data.py` to fetch the elevation tiles and roads, then `sh scripts/run_all.sh` |
| **For the portfolio** | `RESUME_AND_INTERVIEW.md` (resume wording, keywords, interview pitch) |
| **Reference answer** | `outputs/` (maps and tables) and every in-between layer in `data/processed/` |

**Data not stored here.** The four Copernicus DEM tiles (about 110 MB) and the Overture roads file (about 40 MB) are too big for GitHub. `scripts/00_download_data.py` downloads them into `data/raw/`; the guide's Part B gives the same links for downloading by hand. The WorldCover clip and the rivers and tanks file are small and are included in `data/raw/`.

---

# 04-qgis: Flood susceptibility map of south Chennai (practice project)

A QGIS project to redo from scratch, test against real floods and explain in interviews.

- **Start here:** `GUIDE.html` (open in any browser, print to PDF if you like). `GUIDE.md` is the same text.
- **Why it is built this way:** `CRITIQUE_LOG.md` (seven rounds of hard review: what was wrong and what changed).
- **Reference results:** `outputs/` – two maps (`flood_susceptibility_map`, `civil_engineering_map`, PNG and PDF), a one-page summary, the class rasters, and tables: class areas, AHP weights, validation (summary, per place, stability, raw layers), road exposure, road-river crossings, site screening.
- **Data:** `data/raw/` (4 Copernicus DEM tiles, WorldCover clip, OpenStreetMap rivers/tanks/roads via Overture Maps), `data/flood_reports.csv` (11 places flooded in 2015/2023, with sources), `data/candidate_sites.csv`.
- **Every in-between layer:** `data/processed/`.
- **QGIS colour style:** `qgis/flood_class_style.qml`.
- **Python version:** `scripts/` – `pip install -r scripts/requirements.txt`, then `sh scripts/run_all.sh` (a few minutes). The last step checks that every number quoted in the guide matches the outputs.

**Areas.** Map: 80.04–80.30 E, 12.85–13.10 N, sea removed, 661 km² of land plus 30 km² of lakes and tanks. Hydrology (rivers and catchments): 79.85–80.32 E, 12.75–13.20 N. Grid: EPSG:32644 (UTM 44N), 30 m.

**Method.** Weighted overlay with AHP weights: ground elevation (building heights stripped) 0.38, distance to rivers/canals 0.22, distance to lakes/tanks ≥ 2 ha 0.22, land cover 0.12, slope 0.06 (CR 0.006).

**Headline results (reference run, 29 Dec 2026).**
- 19.6% of land is High or Very high; 25% of built-up land (83 km²).
- Test against 11 reported flood places: 40.5% of their land is High or Very high (lift 2.06), AUC 0.66 (0.63 built-up only), stable for 500–1,000 m check circles. Catches the Velachery–Pallikaranai basin and Adyar banks; misses the western suburbs (river and tank overflow, which needs a hydraulic model).
- 194 km of major road (bridges and flyovers left out) and 266 km of district road in High or Very high land; 116 road-river crossings, 36 priority A (large catchment in risky land), led by the Adyar bridges.

**Resume lines, keywords and a 60-second pitch:** `RESUME_AND_INTERVIEW.md` (use after rebuilding the project yourself). **Portfolio one-pager:** `outputs/project_one_pager.pdf`.

**Not used, and why.** Rainfall (almost the same across a 30 km area); Sentinel-2 flood images (Dec 2023 scenes 80–98% cloud over the area); Sentinel-1 radar and the bare-earth FABDEM (not reachable from the machine that built the kit; both are good next steps on Adhavan's own laptop).
