# Resume lines, keywords and interview pitch

**Project title to use:** Flood-risk screening of south Chennai for roads, drainage and site planning (QGIS)

**Rule:** use these only after you have rebuilt the project yourself in QGIS. If your own run gives slightly different numbers, use yours. Be open that it was a guided project; what makes it yours is that you can redo every step and explain every choice.

## Resume lines by target role (pick 2 or 3)

**GIS analyst / GIS engineer**
- Built a flood-risk screening map of 661 km² of south Chennai in QGIS from free satellite elevation, land cover and OpenStreetMap data, combining five factors in a weighted overlay.
- Tested the map against 11 places reported flooded in 2015 and 2023: flooded places were twice as likely to be rated high risk, and I traced why it missed suburbs flooded by river overflow.
- Worked out river catchments with GRASS r.watershed and ranked 116 road-river crossings for inspection by upstream catchment and flood class.

**Infrastructure / urban planning, highways, drainage**
- Screened 661 km² of south Chennai for flood risk and found 83 km² of built-up land and 194 km of major road in high-risk zones.
- Produced a priority list of 36 bridges and culverts with large catchments in high-risk land, led by the Adyar river crossings, for inspection planning.
- Wrote a site-screening rule (avoid, study first, normal design) and applied it to candidate sites with the map.

**Planning and project controls, quantity surveying**
- Built a GIS flood screen that gives any site a flood-risk class for the project risk register, tested against the 2015 and 2023 floods.
- Measured flood exposure (83 km² of built-up land, 194 km of major road) to support early planning of drainage and raised-plinth work.

## Keywords for job portals

Claim after doing the QGIS work: QGIS, GRASS GIS, raster analysis, raster calculator, reclassification, weighted overlay, multi-criteria decision analysis (AHP), hydrological analysis, flow accumulation, catchment delineation, proximity analysis, buffers, zonal statistics, vector overlay, OpenStreetMap, Copernicus DEM, ESA WorldCover, map layout, flood risk, drainage, site screening.

Claim **only if you also run and can explain the Python scripts**: Python, rasterio, GeoPandas, NumPy, ROC/AUC validation.

## 60-second pitch

"South Chennai floods almost every monsoon, so I built a flood-risk screen for 661 square kilometres from Tambaram to the coast. I used free satellite elevation and land cover plus OpenStreetMap rivers, tanks and roads in QGIS, scored five factors such as ground level and distance to rivers and tanks, and weighted them with AHP. Then I tested it: the places reported flooded in 2015 and 2023 were twice as likely to be rated high risk as land in general. It also showed me its limits: it misses suburbs like Mudichur that flood when the Adyar and its tanks overflow, which needs a river model. Finally I used it like an engineer: 194 km of major road and 83 km² of built-up land sit in high-risk zones, and I ranked 116 road-river crossings, led by the Adyar bridges, for inspection."

## Tough questions (the rest are in GUIDE Part J)

- **"Did you do this yourself?"** "It was a guided project. I rebuilt every step myself in QGIS, and the choices I can defend are X and Y." (Pick two you understand best, for example removing building heights and leaving out ponds under 2 ha.)
- **"Is this good enough to decide where to build?"** "No. It is a screening tool. A real decision needs a site survey of ground levels, local flood history and, for big projects, a hydrological study."
- **"What was the hardest part?"** "Testing it against real flood reports, and working out why it fails in the western suburbs. A popular factor, height above the nearest drain, also did worse than plain elevation, and I had to understand why before leaving it out."
