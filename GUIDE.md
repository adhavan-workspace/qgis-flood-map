# Flood susceptibility map of south Chennai in QGIS: a step-by-step guide

**Time:** about 4 evenings. **Software:** QGIS 3.34 LTR or newer, free, plus Excel.

## What you will make, and why

You will make a map that splits south Chennai, from Tambaram and Mudichur to the coast, into five classes from **very low** to **very high** chance of flooding. Then you will use it the way a civil engineer would: to see which roads, bridges, culverts and building sites sit in risky land.

This is a **flood susceptibility map**. It shows *where water is likely to collect*, based on the ground: how low it is, how close it is to rivers, canals and tanks, and what covers it. It does not predict one particular storm, its depth, or how often it happens. Say this clearly in interviews: it is a **screening tool**, the first step before a proper hydrological study.

**Why a flood map, and why here?** Everyone remembers the 2015 floods and Cyclone Michaung in December 2023. That gives you something rare in a student project: real flood reports to **test your map against**. A map you have tested, with known weak spots, is worth far more in an interview than a pretty map.

### What you will be able to say at the end

- About 25% of the built-up land in the area (83 km²) is High or Very high.
- Places reported flooded in 2015 or 2023 are about **twice as likely** to be marked High or Very high as land in general.
- 36 road crossings over rivers sit in risky land with a large upstream catchment, led by the Adyar bridges.
- Where the map fails (the western suburbs) and why.

### The method in one paragraph

Five **factors** make a place flood-prone. Each one becomes a map. Every 30 m × 30 m cell of every map gets a **score from 1 (safe) to 5 (risky)**. **AHP** decides how much each factor counts, as **weights** that add up to 1. Adding the five scores with those weights gives a number from 1 to 5 for every cell, cut into five classes. Then you **test** the result against reported floods and **use** it for roads, crossings and sites.

| Factor | Why it matters | Weight |
|---|---|---|
| Ground elevation | Water ends up on low ground | 0.38 |
| Distance to rivers and canals | Land next to the Adyar, Buckingham Canal and others floods when they overflow | 0.22 |
| Distance to lakes and tanks (eris), 2 ha or bigger | Tanks overflow or breach onto nearby land | 0.22 |
| Land cover | Roofs and roads send water off fast; trees soak it up | 0.12 |
| Slope | Flat land drains slowly (weak here, see Part D) | 0.06 |

### What is in the kit folder (`04-qgis`)

| Folder / file | What it is |
|---|---|
| `GUIDE.md` / `GUIDE.html` | This guide |
| `CRITIQUE_LOG.md` | Every problem found in three rounds of review and how it was fixed. Read it: it is your interview preparation. |
| `data/raw/` | Elevation tiles, land cover, OpenStreetMap rivers/tanks/roads (via Overture Maps) |
| `data/flood_reports.csv` | 11 places reported flooded in 2015 or 2023, with sources |
| `data/candidate_sites.csv` | Three example sites for the screening exercise |
| `data/processed/` | Every in-between layer from the reference run, so you can compare yours |
| `outputs/` | Reference maps, the final rasters and every result table |
| `qgis/flood_class_style.qml` | Colour style for the class map |
| `scripts/` | The same workflow in Python (Part K) |

**Rule for learning:** do every step yourself in QGIS first. Open the matching file in `data/processed/` or `outputs/` only to check, or when stuck. Your numbers will be close to the reference, not identical, because some QGIS tools work slightly differently from the Python ones.

---

## Part A. Set up

**A1. Install QGIS.** From the official QGIS website (qgis.org), download the **Long Term Release (LTR)** standalone installer for Windows. It includes the GRASS tools used in Parts B and C.

**A2. Folders.** Make `D:\GIS\chennai_flood\` with `raw`, `work` and `final` inside. Copy the kit's `data\raw\*` and the two CSV files into `raw`.

**A3. Project.** Open QGIS, *Project > Save As* `chennai_flood.qgz`. Save often.

**A4. Project CRS.** Click the CRS button at the bottom right, search `32644`, pick **WGS 84 / UTM zone 44N**.

**A5. Switch on the GRASS tools.** *Plugins > Manage and Install Plugins > Installed*, tick **GRASS GIS provider** (in some versions it is called *GRASS Processing Provider*). Then open the Processing Toolbox (Ctrl+Alt+T) and search `r.watershed`: if it appears, you are ready.

**A6. Two habits that save hours.**
- Name every output as the guide says. The Raster Calculator refers to layers by their name in the Layers panel plus the band, for example `"dem_ground@1"` is band 1 of the layer called `dem_ground`.
- After every step, look at the new layer (zoom in, click a few cells with the *Identify* tool) and compare with the **Check** line. Most mistakes show up as a layer that is all one colour or all empty.

**Time plan:** Parts A–B one evening, C–F one evening, G–H one evening, I–J one evening.

> **Why UTM 44N?** Satellite data comes in degrees, and a degree is not a fixed distance, so "250 m from the river" cannot be measured in degrees. UTM uses metres. Chennai (about 80°E) is in UTM zone 44 (78°E to 84°E).

---

## Part B. Get the data and prepare it

### B1. The data

| Data | What it is | Where |
|---|---|---|
| **Copernicus DEM GLO-30** | 30 m elevation, from the European Space Agency | 4 tiles, about 110 MB in total (links below) |
| **ESA WorldCover 2021** | 10 m land cover from Sentinel satellites | streamed into QGIS (B3) |
| **OpenStreetMap rivers, canals, tanks, roads** | mapped by volunteers; delivered through Overture Maps | in the kit: `overture_water_2026-12-16.gpkg` and `overture_roads_2026-12-16.gpkg` |

Elevation tiles (paste each link into a browser; the name tells you the 1° square, e.g. `N12_00_E080_00` is 12°N to 13°N, 80°E to 81°E):

- `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N12_00_E079_00_DEM/Copernicus_DSM_COG_10_N12_00_E079_00_DEM.tif`
- `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N12_00_E080_00_DEM/Copernicus_DSM_COG_10_N12_00_E080_00_DEM.tif`
- `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N13_00_E079_00_DEM/Copernicus_DSM_COG_10_N13_00_E079_00_DEM.tif`
- `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N13_00_E080_00_DEM/Copernicus_DSM_COG_10_N13_00_E080_00_DEM.tif`

> **Two facts about this DEM you must know.** (1) It is a **surface** model: in the city it includes building heights, so built-up areas look higher than the ground. B5 fixes most of that. (2) Its stated vertical accuracy is **under 4 m** (90% of points). In a city as flat as Chennai, that error is as big as many real height differences, which explains several results later.

*Optional:* to get fresh OpenStreetMap data yourself, install the **QuickOSM** plugin and query `waterway` = `river`, `canal`, `stream`, `natural` = `water`, and `highway` for the same area. It is the same source as the kit files, so results should be very close.

**B2. Join the tiles.** *Raster > Miscellaneous > Merge*, tick all four tiles, save `work\dem_merged.tif`.

**B3. Stream the land cover.** *Layer > Add Layer > Add Raster Layer*, source type **Protocol: HTTP(S), cloud, etc.**, URI:
`https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N12E078_Map.tif`
(the full tile is about 120 MB, but QGIS only downloads the part you use). The kit's `WorldCover_2021_Chennai_clip.tif` is the same data, already cut.

| Value | Class | Value | Class |
|---|---|---|---|
| 10 | Trees | 50 | Built-up |
| 20 | Shrubland | 60 | Bare / sparse |
| 30 | Grassland | 80 | Permanent water |
| 40 | Cropland | 90 | Herbaceous wetland (marsh) |

### B4. Two areas on one 30 m grid

Water that floods south Chennai comes from further west (Chembarambakkam lake, the upper Adyar). So rivers and catchments are worked out on a **bigger "hydrology" box**, and the map shows a **smaller "map" box** inside it.

Run *Raster > Projections > Warp (Reproject)* four times:

| Output | Input | Resampling | Extent (enter exactly, `[EPSG:32644]`) |
|---|---|---|---|
| `work\hydro_dem.tif` | `dem_merged` | Bilinear | `375150,426330,1409580,1459560` |
| `work\hydro_lc.tif` | WorldCover | **Mode** | `375150,426330,1409580,1459560` |
| `work\dem.tif` | `dem_merged` | Bilinear | `395820,424140,1420650,1448400` |
| `work\lc.tif` | WorldCover | **Mode** | `395820,424140,1420650,1448400` |

For all four: target CRS EPSG:32644, output resolution 30. Check (*Properties > Information*): the hydrology layers are **1706 × 1666** cells, the map layers **944 × 925**.

> **Why two resampling methods?** Elevation is a smooth number, so averaging neighbours (bilinear) is right. Land cover is a category: you cannot average "trees" and "built-up", so **Mode** takes the most common 10 m class in each 30 m cell.

**B5. Remove the sea.** The sea is not land that floods, and if it stays in, it spoils two later steps (the building filter in B6 and the distance to tanks in C2). The kit has two land-only polygons: `data\processed\hydro_study_area.gpkg` (hydrology box) and `data\processed\study_area.gpkg` (map box). *Raster > Extraction > Clip Raster by Mask Layer*, four times:

| Input | Mask | Save |
|---|---|---|
| `hydro_dem` | `hydro_study_area` | `work\hydro_dem_land.tif` |
| `hydro_lc` | `hydro_study_area` | `work\hydro_lc_land.tif` |
| `dem` | `study_area` | `work\dem_land.tif` |
| `lc` | `study_area` | `work\lc_land.tif` |

In each: untick **Match the extent of the clipped raster to the extent of the mask layer**, tick **Keep resolution of input raster**, and set **Assign a specified nodata value** to `-9999` (DEM) or `0` (land cover). The grid sizes must stay 1706 × 1666 and 944 × 925.

*Want to make the polygon yourself?* Raster Calculator `"lc@1" = 80`, *Polygonize*, select the huge polygon touching the east edge (the Bay of Bengal), then *Difference*: map box minus that polygon.

**Check:** style `dem_land` with *Singleband pseudocolor*, min 0, max 40. You should see a low (blue) strip from Velachery south to the Pallikaranai marsh, the Adyar valley, and higher ground in the west and around St. Thomas Mount. The sea is empty.

**B6. Strip building heights (ground estimate).** Processing Toolbox:

1. **r.neighbors** on `hydro_dem_land`: method **minimum**, neighbourhood size **5**. Save `work\hydro_min.tif`.
2. **r.neighbors** on `hydro_min`: method **average**, size **5**. Save `work\hydro_ground.tif`.
3. Raster Calculator: use the ground value only where the land is built-up, and never go above the original DEM:
```
("hydro_lc_land@1" = 50) * ( ("hydro_ground@1" < "hydro_dem_land@1") * "hydro_ground@1" + ("hydro_ground@1" >= "hydro_dem_land@1") * "hydro_dem_land@1" ) + ("hydro_lc_land@1" != 50) * "hydro_dem_land@1"
```
Save `work\hydro_dem_ground.tif`.
4. Cut it to the map: *Clip Raster by Mask Layer* with `study_area` (same settings as B5). Save `work\dem_ground.tif`.

> **What this does:** a building is a narrow bump. Taking the lowest value within 150 m removes the bump, and averaging smooths the result. Doing it only on built-up land keeps real hills (St. Thomas Mount, Pallavaram hills) at their true height. In Round 2 of the review the first version shaved the hills too, and in Round 6 we found the sea must be removed first, or beach-side houses take the sea's height.

**Check:** click a few cells in `dem_ground` with *Identify*. Half the map should be below about 16 m and a tenth below about 4 m; the highest cells (Pallavaram hills) are around 170 m.

## Part C. Make the factor layers

### C1. Rivers and canals raster

1. Load `overture_water_2026-12-16.gpkg`. Open its attribute table.
2. *Select by Expression*: `"class" IN ('river','canal','stream') OR "subtype" = 'river'`. These are the main channels; storm drains and ditches are left out.
3. *Raster > Conversion > Rasterize*: input the selected lines (**Selected features only** ticked), fixed burn value **1**, output units **Georeferenced units**, width and height **30**, extent `375150,426330,1409580,1459560`, tick **Burn all touched pixels**, **Pre-initialize** with 0. Save `work\hydro_rivers.tif`.

### C2. Lakes, tanks and marsh raster (2 ha and bigger)

1. In the water layer, *Select by Expression*: `"subtype" IN ('lake','reservoir','pond') AND geometry_type($geometry) = 'Polygon'`. *Export > Save Selected Features As* `work\tanks.gpkg` in EPSG:32644.
2. WorldCover water and marsh (sea already removed in B5): Raster Calculator `("hydro_lc_land@1" = 80) OR ("hydro_lc_land@1" = 90)`, then *Raster > Conversion > Polygonize*, then *Extract by expression* `"DN" = 1`. Save `work\wc_water.gpkg`.
3. Join them and measure each joined patch: *Merge Vector Layers* (`tanks` + `wc_water`), then *Dissolve* (no field), then *Multipart to singleparts*, then *Extract by expression* `$area >= 20000` (20,000 m² = 2 ha). Save `work\water_2ha.gpkg`.
4. **Rasterize** `water_2ha` as in C1 (burn 1, 30 m, hydrology extent, pre-initialize 0, do **not** tick all touched). Save `work\hydro_water.tif`.

> **Why 2 ha, and why join first?** Round 2 of the review found that 787 tiny ponds each drew a "High" ring around themselves, although together they hold only 2% of the water area. A 0.5 ha pond does not flood a neighbourhood; a 300 ha tank can. Joining before measuring means a small pond that is really part of a bigger tank is kept (Round 6 fix).

**Check:** about 440 separate water bodies remain, from Chembarambakkam lake in the west to the Pallikaranai marsh. There should be no water along the coast except the Adyar mouth.

### C3. Upstream catchment (for the bridge and culvert check in Part I)

1. Burn the known water into the ground DEM so flow follows real channels. Raster Calculator:
```
"hydro_dem_ground@1" - 5 * ( ("hydro_rivers@1" + "hydro_water@1") > 0 )
```
Save `work\hydro_burned.tif`.
2. **r.watershed**: elevation `hydro_burned`, minimum size of exterior watershed basin `1111`, tick **Enable Single Flow Direction (D8) flow**. Keep only the output **Number of cells that drain through each cell**, save `work\hydro_accum.tif`.

> **Flow accumulation in plain words:** each cell sends its water to its lowest neighbour. Counting how many cells drain through a cell gives its upstream catchment: cells × 900 m² = catchment area. A bridge with 600 km² upstream must carry far more water than a culvert with 2 km².

### C4. Distances

*Raster > Analysis > Proximity (Raster Distance)*, twice, on the hydrology rasters (so that a river just outside the map still counts):

| Input | Target pixel values | Distance units | Save |
|---|---|---|---|
| `hydro_rivers` | 1 | Georeferenced coordinates | `work\hydro_dist_rivers.tif` |
| `hydro_water` | 1 | Georeferenced coordinates | `work\hydro_dist_water.tif` |

Clip both, and `hydro_accum`, with `study_area` (same settings as B5). Save `work\dist_rivers.tif`, `work\dist_water.tif`, `work\accum.tif`.

**Check:** median distance to rivers and canals about 960 m (furthest about 5 km); median distance to lakes and tanks about 720 m (furthest about 4 km); the biggest catchment in `accum` is about 660 km² (Adyar at Kotturpuram), that is about 735,000 cells.

### C5. Slope

*Raster > Analysis > Slope* on `dem_ground`, Z factor 1. Save `work\slope.tif`.

**Check:** half the land is under 1°; steep values (up to about 50°) appear only on the hills and quarry edges.

---

## Part D. Decide the weights with AHP

AHP (Analytic Hierarchy Process) turns "A matters more than B" into weights. Compare factors two at a time on Saaty's scale (1 = equal, 2 = slightly more, 3 = moderately more, 4 = moderately to strongly more, 5 = strongly more). Fill the top half; the bottom half is the reciprocal.

| | Elevation | Dist. rivers | Dist. tanks | Land cover | Slope |
|---|---|---|---|---|---|
| **Elevation** | 1 | 2 | 2 | 3 | 5 |
| **Dist. rivers** | 1/2 | 1 | 1 | 2 | 4 |
| **Dist. tanks** | 1/2 | 1 | 1 | 2 | 4 |
| **Land cover** | 1/3 | 1/2 | 1/2 | 1 | 2 |
| **Slope** | 1/5 | 1/4 | 1/4 | 1/2 | 1 |

The reasoning behind each judgement: south Chennai floods where the ground is low, next to rivers and canals that overflow, and next to tanks that overflow or breach (rivers and tanks are judged equal). Land cover changes how fast water runs off. Slope matters least, because in this flat city most "slope" is DEM error.

In Excel:

1. Type the table into B2:F6 (fractions as `=1/3`).
2. Column totals in row 7: `=SUM(B2:B6)`, copied across.
3. Normalised table: each cell divided by its column total, e.g. `=B2/B$7`.
4. Weight = average of each row of the normalised table: **0.380, 0.221, 0.221, 0.117, 0.061**.
5. Consistency: for each row, `=SUMPRODUCT(B2:F2, weights)` divided by that row's weight; the average is λmax ≈ **5.026**. CI = (λmax − 5) / 4 = **0.006**; CR = CI / 1.12 = **0.006**. Under 0.10 means the judgements do not contradict each other.

Rounded weights: **0.38, 0.22, 0.22, 0.12, 0.06** (sum 1.00). Reference: `outputs\ahp_weights.csv`.

---

## Part E. Score each factor from 1 to 5

Processing Toolbox > **Reclassify by table**, once per factor. In *Advanced parameters*: **Range boundaries** `min <= value < max`, **Output no data value** `0`, **Output data type** `Byte`.

**Ground elevation** (`dem_ground`, metres): save `work\score_elevation.tif`

| Min | Max | Score |
|---|---|---|
| -1000 | 5 | 5 |
| 5 | 10 | 4 |
| 10 | 15 | 3 |
| 15 | 25 | 2 |
| 25 | 10000 | 1 |

**Distance to rivers and canals** (`dist_rivers`): save `work\score_dist_rivers.tif`

| Min | Max | Score |
|---|---|---|
| 0 | 250 | 5 |
| 250 | 750 | 4 |
| 750 | 1500 | 3 |
| 1500 | 3000 | 2 |
| 3000 | 100000 | 1 |

**Distance to lakes and tanks** (`dist_water`): save `work\score_dist_water.tif`

| Min | Max | Score |
|---|---|---|
| 0 | 100 | 5 |
| 100 | 300 | 4 |
| 300 | 600 | 3 |
| 600 | 1200 | 2 |
| 1200 | 100000 | 1 |

**Land cover** (`lc_land`): save `work\score_landcover.tif`

| Min | Max | Score | Why |
|---|---|---|---|
| 10 | 11 | 1 | Trees soak up water |
| 20 | 21 | 2 | Shrubs |
| 30 | 31 | 2 | Grass |
| 40 | 41 | 3 | Cropland (paddy holds water) |
| 50 | 51 | 4 | Built-up (water runs straight off) |
| 60 | 61 | 3 | Bare ground |
| 80 | 81 | 5 | Water |
| 90 | 91 | 5 | Marsh |

**Slope** (`slope`, degrees): save `work\score_slope.tif`

| Min | Max | Score |
|---|---|---|
| 0 | 1 | 5 |
| 1 | 2 | 4 |
| 2 | 4 | 3 |
| 4 | 8 | 2 |
| 8 | 90 | 1 |

> **How the limits were set:** from how the values spread in this area (for example, half the land is below about 16 m and a tenth is below about 4 m), and so that each class is a distance an engineer can picture.

---

## Part F. Combine and classify

**F1. Weighted overlay.** Raster Calculator:
```
0.38*"score_elevation@1" + 0.22*"score_dist_rivers@1" + 0.22*"score_dist_water@1" + 0.12*"score_landcover@1" + 0.06*"score_slope@1"
```
Save `final\flood_score.tif`.

**Check:** values run from 1.0 to 5.0; half the land scores below about 2.8.

**F2. Five classes.** Reclassify by table (same settings as Part E):

| Min | Max | Class |
|---|---|---|
| 0 | 1.8 | 1 Very low |
| 1.8 | 2.6 | 2 Low |
| 2.6 | 3.4 | 3 Moderate |
| 3.4 | 4.2 | 4 High |
| 4.2 | 6 | 5 Very high |

Save `final\flood_class.tif`.

**F3. Style.** *Properties > Symbology > Style > Load Style*: the kit's `qgis\flood_class_style.qml`. Put the clipped `hydro_water` on top (value 1 blue, value 0 transparent) and the rivers layer as thin blue lines.

**F4. Area of each class.** Lakes, tanks and marsh are water anyway, so leave them out: Raster Calculator `"flood_class@1" * ("lc_land@1" != 80) * ("lc_land@1" != 90)`, then **Raster layer unique values report**. Reference (land only):

| Class | km² | % of land |
|---|---|---|
| Very low | 34.8 | 5.3 |
| Low | 222.1 | 33.6 |
| Moderate | 274.2 | 41.5 |
| High | 104.5 | 15.8 |
| Very high | 25.4 | 3.8 |

**What each class means on the ground** (`outputs\class_profile.csv`, medians over land in each class). Use this when someone asks "what does High mean?":

| Class | Ground level | Distance to river/canal | Distance to lake/tank | Built-up |
|---|---|---|---|---|
| Very low | 32.5 m | 2,666 m | 902 m | 6% |
| Low | 20.7 m | 1,398 m | 870 m | 35% |
| Moderate | 14.1 m | 844 m | 785 m | 60% |
| High | 5.5 m | 531 m | 570 m | 66% |
| Very high | 2.4 m | 189 m | 161 m | 57% |

So "Very high" typically means land about 2 m above sea level, within about 200 m of a river and a tank. Make this table yourself with **Zonal statistics** (median) of `dem_ground`, `dist_rivers` and `dist_water` over the polygonized classes.

Built-up land in High or Very high: Raster Calculator `"flood_class@1" * ("lc_land@1" = 50)`, unique values report, add classes 4 and 5. Reference: **83 km² of 328 km² (25%)**.

---

## Part G. Make the map layout

1. *Project > New Print Layout*, name it `Flood map`.
2. *Add Item > Add Map* over most of the page.
3. Title label: "Flood susceptibility, south Chennai".
4. *Add Legend* (untick *Auto update*, keep only the class map, water and rivers).
5. *Add Scale Bar* in kilometres, *Add North Arrow*.
6. Credits label: "Data: Copernicus DEM GLO-30; ESA WorldCover 2021; © OpenStreetMap contributors (via Overture Maps). Screening model, not an official flood map. Map: S K Adhavan."
7. *Layout > Export as Image* (300 dpi) and *Export as PDF*.

Compare with the reference:

![Reference map](outputs/flood_susceptibility_map.png)

---

## Part H. Test the map against real floods

This is what turns a coloured map into an engineering result.

**H1. Load the flood reports.** *Layer > Add Delimited Text Layer*, `flood_reports.csv` (X `lon`, Y `lat`, CRS EPSG:4326). The 11 places were named as flooded in 2015 or December 2023 by Wikipedia, Deccan Herald, Citizen Matters or Business Standard; the sources are in the file.

**H2. Check circles.** A locality is an area, not a point. *Vector > Geoprocessing > Buffer*, distance **750** m (the layer must be in EPSG:32644 first: *Reproject Layer*). Save `work\report_circles.gpkg`.

**H3. Count classes inside each circle.** Processing Toolbox > **Zonal histogram**: raster = the land-only class raster from F4, vector = `report_circles`. It adds columns `HISTO_1` to `HISTO_5`. Field Calculator, new field `pct_hvh`:
```
100 * ("HISTO_4" + "HISTO_5") / ("HISTO_1" + "HISTO_2" + "HISTO_3" + "HISTO_4" + "HISTO_5")
```

**H4. Compare with all land.** From F4, 19.6% of all land is High or Very high. Add up the five HISTO columns over all circles and work out the same percentage. Reference: **40.5%**. The ratio 40.5 / 19.6 = **2.06** is called the **lift**: flooded places are about twice as likely to be marked risky.

Reference per place (`outputs\validation_localities.csv`):

| Place | % High/VH in circle | Verdict |
|---|---|---|
| Velachery, Taramani, Perungudi, Saidapet, Pallikaranai | 68 to 97 | Caught |
| Madipakkam | 25 | Partly |
| Mudichur, Perungalathur, Anakaputhur, Tambaram, Chennai Airport | 0 to 4 | **Missed** |

**H5. Understand the misses.** All five misses are western suburbs at 15 to 40 m. They flooded when the Adyar and its tanks overflowed during extreme rain (in 2015 the reports describe floodwater up to several metres deep there). A terrain-only map scores them low because they are not low ground. Seeing that needs a **hydraulic model** (river flows, tank releases, channel capacity), for example HEC-RAS. This is the honest limit of the method, and a very good interview answer.

**H6. AUC (from the Python script).** AUC asks: pick a cell near a reported flood and a random land cell; how often does the first have the higher score? 0.5 is guessing, 1.0 is perfect; 0.6 to 0.7 is modest, above 0.7 good. Reference: **0.66** for all land and **0.63** comparing only built-up land with built-up land (fairer, because flood reports only come from where people live). It hardly changes with 500 m or 1,000 m circles. The QGIS steps above give you the lift; the script `05_validate.py` gives the AUC (Part K).

> **Two more honest findings from the test.** (1) **HAND** (height above nearest drainage), a popular flood factor, did worse than plain elevation here (AUC under 0.5), because the DEM's 4 m error swamps the small height differences of a flat city. (2) **Equal weights** (0.2 each) score about the same as the AHP weights (AUC 0.67 to 0.70). With only 11 test places you cannot show the AHP weights are better. Both findings are in `CRITIQUE_LOG.md`.

---

## Part I. Use it like a civil engineer

### I1. Roads in risky land

1. Load `overture_roads_2026-12-16.gpkg`, reproject to EPSG:32644, and clip to `study_area`.
2. Make class polygons: *Polygonize* `flood_class`, then *Fix geometries*.
3. *Vector > Geoprocessing > Intersection*: roads × class polygons. Field Calculator: new field `km` = `$length / 1000`.
4. Processing Toolbox > **Statistics by categories**: sum of `km`, categories `class` and `DN`.

Reference (`outputs\road_exposure.csv`): **194 km of major road** (motorway, trunk, primary) and **266 km of district road** run through High or Very high land, about a quarter of each. Divided roads count once per direction.

> **Leave out bridges and flyovers.** An elevated deck does not flood, even when the land under it does. Overture marks them (`bridge_parts` field in the roads file: `all`, or the part of the segment as fractions). The reference leaves out 171 km of bridge and flyover deck; counting them would have overstated major-road exposure by about a third (Round 7 fix). In QGIS, the quick version is to delete segments whose `bridge_parts` is `all` before step 3.

### I2. Bridges and culverts to check

Every place a main road crosses a river or canal is a bridge or culvert that must pass flood water.

1. Select major and district roads: `"class" IN ('motorway','trunk','primary','secondary','tertiary')`.
2. *Vector > Analysis Tools > Line Intersections*: selected roads × the rivers selection from C1. Save `work\crossings.gpkg`.
3. **Clean it.** Zoom along the Cooum in the north: the elevated Chennai Port-Maduravoyal Expressway runs along the river and "crosses" it dozens of times. Those are not crossings. Delete points where the road runs along the river rather than across it, and keep one point per bridge (divided roads give two). The reference script does this automatically (crossing angle at least 30°, points within 150 m merged) and goes from 270 raw intersections to **116**.
4. **Sample raster values**: input `crossings`, raster `accum`, and set **Output column prefix** to `accum_` (the default is `SAMPLE_`). The new field is `accum_1`. Field Calculator, new decimal field `catchment_km2` = `abs("accum_1") * 900 / 1000000`. Sample `flood_class` the same way with prefix `class_`.
5. Priority: **A** = on a river or stream, catchment 10 km² or more, **and** High/Very high land; **B** = High/Very high land; **C** = the rest.

> **Canals are different.** Buckingham Canal and similar canals are flat, tidal and joined to several outfalls, so a flow-accumulation "catchment" there means nothing. Canal crossings are ranked by flood class only (at most B) and need the drainage department's records (Round 7 fix).

> **Why catchment?** The rational method (Q = C·i·A) says the design flood a culvert must carry grows with its catchment area A. A big catchment in flood-prone land is where a blocked or undersized opening does the most damage.

Reference (`outputs\road_river_crossings.csv`): **36 priority A crossings**, led by the Adyar bridges at Kotturpuram, Anna Salai (Grand Southern Trunk Road) and Jafferkhanpet, each with over 600 km² upstream within the hydrology box. Two cautions: catchments of the biggest rivers are cut off at the edge of the hydrology box, so read them as "at least"; and below controlled tanks such as Chembarambakkam, releases (not rain alone) set the flow, so the natural catchment overstates the peak in normal years and understates it when the tank must release fast.

**What an engineer does next with a priority A crossing:** (1) inspect it for silt, debris and encroachment in the waterway, which is the most common cause of road flooding at bridges and culverts; (2) get the drawings or measure the waterway opening; (3) estimate the design flood with the rational method or a unit hydrograph, using rainfall intensity–duration–frequency data for Chennai from IMD and the time of concentration of the catchment; (4) compare the design flood with what the opening can pass, and list the crossings that fall short.

![Civil engineering map](outputs/civil_engineering_map.png)

### I3. Screen a building site

Load `candidate_sites.csv` (they are locality centres used only as examples), reproject to EPSG:32644, and run **Sample raster values** four times (`flood_class`, `dem_ground`, `dist_rivers`, `dist_water`), giving each a clear prefix such as `class_`, `ground_`. Then apply this screening rule:

| Class | Screening action (a suggestion for early planning, not a building-rule requirement) |
|---|---|
| Very high | Avoid for new building if any alternative exists. Otherwise: site flood study, plinth above the highest recorded flood level, no basement, storm water detention. |
| High | Build only after a site flood study: check 2015 and 2023 water levels with neighbours and the local body, raise the plinth, no basement, on-site drainage. |
| Moderate | Normal design plus a check of local flood history and road level; drain the site to the nearest storm drain. |
| Low / Very low | Normal practice; design site drainage. |

Reference (`outputs\site_screening.csv`): near Pallikaranai Marsh = High; Madipakkam = Moderate; St. Thomas Mount = Low.

> **Never design from DEM heights.** The heights in this kit are satellite values (Copernicus DEM, EGM2008 geoid, error under 4 m). Plinth, road and drain levels must come from a site survey (total station or DGPS) tied to a Survey of India benchmark, and the "highest recorded flood level" from local records and neighbours, not from this map (Round 7 fix).

---

## Part J. Explaining it in an interview

**One-line summary:** "I built a flood susceptibility map of 661 km² of south Chennai in QGIS from free satellite and OpenStreetMap data, tested it against 11 places reported flooded in 2015 and 2023, and used it to rank 116 road-river crossings for inspection."

Questions to be ready for:

- **How do you know it works?** Flooded places are twice as likely to be marked High or Very high (lift 2.06); AUC 0.66, which is a modest result (above 0.7 would be good). It catches the Velachery-Pallikaranai basin and the Adyar banks, and misses the western suburbs that flood from river and tank overflow.
- **Why not HAND?** I tested it; it did worse than elevation here because the DEM error (under 4 m) is bigger than most HAND differences in a flat city.
- **Why AHP if equal weights did as well?** AHP makes the judgement explicit and checkable (CR 0.006). With 11 test points I cannot prove the weights are better than equal weights, and I say so.
- **Why remove building heights?** The DEM is a surface model; buildings make built-up land look higher and safer than it is.
- **Why leave out ponds under 2 ha?** They created artificial high-risk rings; small ponds do not flood neighbourhoods.
- **Why no rainfall layer?** Across 30 km the rainfall map hardly changes (Chennai averages about 1,400 mm a year, mostly in the north-east monsoon). For a district or state map you would add it, for example from IMD gridded data.
- **What are the limits?** Screening only: no depths, no return periods, no storm drain or culvert capacities, no tide or storm surge (high tide backs up the Adyar mouth, Buckingham Canal and Okkiyam Maduvu so drains near the coast cannot empty), no tank releases, 2021 land cover, a 4 m DEM error, reporting bias in the test data.
- **How would you improve it?** A bare-earth DEM (for example FABDEM or a city LiDAR survey), the actual 2015 or 2023 flood extent from Sentinel-1 radar for a proper test, and a hydraulic model of the Adyar for the western suburbs.
- **How is it useful on a project?** Land screening before purchase, plinth and road levels, storm water design, a priority list of bridges and culverts, and the flood line of a project risk register.

---

## Part K. The Python version (optional)

`scripts\` runs the whole method, with each script naming the guide part it matches:

| Script | Does |
|---|---|
| `00_download_data.py` | Downloads every input (not needed: the kit has them) |
| `01_prepare_inputs.py` | Part B |
| `02_terrain_and_water.py` | Part C (and the HAND test) |
| `03_ahp_weights.py` | Part D |
| `04_reclassify_and_overlay.py` | Parts E and F |
| `05_validate.py` | Part H, including AUC and the stability checks |
| `06_civil_checks.py` | Part I |
| `07_make_maps.py` | Part G |

On a laptop with Python 3:
```
pip install -r scripts/requirements.txt
sh scripts/run_all.sh
```
On Windows without `sh`, run the `python scripts\0X_....py` lines from `run_all.sh` one by one. It takes a few minutes. Try changing a weight in `03_ahp_weights.py` or a limit in `04_reclassify_and_overlay.py`, rerun, and watch the validation numbers in `outputs\validation_summary.csv` move.

## Part L. How close is close enough, and when something goes wrong

**Your numbers versus the reference.** QGIS's GRASS and GDAL tools do a few things slightly differently from the Python reference (mainly flow accumulation and polygon edges), so expect small differences:

| Result | Reference | Fine if yours is within |
|---|---|---|
| Class areas (% of land) | see F4 | ±3 percentage points each |
| Built-up land in High + Very high | 25% | 22% to 28% |
| Lift in H4 | 2.06 | 1.7 to 2.4 |
| Road-river crossings after cleaning | 116 | ±15 |
| Top crossings | Adyar bridges | the same Adyar bridges near the top |
| Priority A crossings | 36 | ±8 |

Outside these ranges, something went wrong. The usual causes:

| Problem | Likely cause and fix |
|---|---|
| r.watershed or r.neighbors not in the toolbox | GRASS provider not enabled (A5). |
| A raster is all one value or empty | Wrong extent or CRS in Warp (B4): check the extent text ends with `[EPSG:32644]`, and the grid size. |
| Raster Calculator says "invalid expression" | A layer name or quote is wrong. Double-click layers in the calculator's list instead of typing names. |
| The whole coast comes out Very high | The sea is still in: redo B5 and use the `_land` layers in B6 and C2. |
| Every pond has a red ring | The 2 ha filter in C2 was skipped. |
| Proximity output is all zeros | The target pixel value is not `1`, or the input raster was not pre-initialised with 0 (C1, C2). |
| Zonal histogram has no HISTO_4 / HISTO_5 columns | No cell of that class falls inside the circles; that is a result, not an error. |
| "Field not found" in the Field Calculator | Check the real field name in the attribute table (for example `SAMPLE_1` if you did not set a prefix). |
| Your map looks right but your numbers are far off | You may have counted lakes and tanks as land: use the land-only raster from F4. |

## Glossary

| Term | Meaning |
|---|---|
| DEM | Digital Elevation Model: a grid of ground heights. |
| Surface model vs ground | A surface model includes buildings and trees; a ground (bare-earth) model does not. |
| CRS, EPSG:32644 | Coordinate Reference System; 32644 is WGS 84 / UTM zone 44N, in metres. |
| Raster | Data stored as a grid of cells (here 30 m × 30 m). |
| Resampling | How cell values are worked out when a grid changes: bilinear for numbers, mode for categories. |
| Reclassify | Turn ranges of values into scores (here 1 to 5). |
| Weighted overlay | Add several score maps, each multiplied by its weight. |
| AHP, CR | Analytic Hierarchy Process: weights from pairwise judgements; CR (consistency ratio) under 0.10 means the judgements agree with each other. |
| Flow accumulation, catchment | How many cells drain through a cell; × 900 m² gives the upstream catchment area. |
| HAND | Height Above Nearest Drainage: tested here and left out (Part H). |
| Lift | Share of flood-report land rated risky ÷ share of all land rated risky. |
| AUC | Chance that a flooded-place cell scores higher than a random land cell; 0.5 = guessing, 1 = perfect. |
| Rational method | Q = C·i·A: peak runoff grows with runoff coefficient C, rain intensity i and catchment area A. |

---

## Data credits

- Copernicus DEM GLO-30: © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA.
- ESA WorldCover 2021 v200: © ESA WorldCover project 2021 / contains modified Copernicus Sentinel data (2021) processed by the ESA WorldCover consortium (CC BY 4.0).
- Rivers, canals, tanks and roads: © OpenStreetMap contributors (ODbL), delivered through Overture Maps release 2026-12-16.
- Flood reports and place coordinates: Wikipedia, Deccan Herald, Citizen Matters, Business Standard (see `data\flood_reports.csv`).
