# Critique log

Each round: review the kit the way a senior civil engineer, an urban flood specialist and a GIS interviewer would, write down what is wrong, fix it, then improve it. Repeat until a round finds nothing significant.

## Round 1 (29 Dec 2026): findings

| # | Severity | Finding | Who would catch it |
|---|---|---|---|
| 1.1 | Critical | **No real validation.** The map was only checked against 4 hand-picked points, and 2 of those came out a class lower than expected. A flood map that has not been tested against real flood records cannot be defended in an interview. | Flood specialist, interviewer |
| 1.2 | Critical | **The drainage was computed inside the map box only.** The Adyar river and its tributaries start west of the box (around Chembarambakkam and the Tambaram-Mudichur belt), so flow accumulation near the west edge is cut off. Mudichur, one of the worst-hit places in both 2015 and 2023, sits just outside the box. | Hydrologist |
| 1.3 | Major | **Absolute elevation is the wrong question, and the DEM includes buildings.** Two places at 10 m can have very different risk depending on how far they sit above the nearest drain. Copernicus DEM is a surface model, so dense built-up areas look several metres higher than the ground (this is why Velachery came out Moderate). | Flood specialist |
| 1.4 | Major | **Area statistics count lakes and the marsh as "Very high land".** That inflates the risky area with places that are water anyway, so the "% of land at risk" figure is misleading. | Civil engineer, careful reviewer |
| 1.5 | Major | **No civil engineering output.** The map stops at colours. A planning or project-controls employer wants to know: which roads and how much built-up land sit in risky zones, where roads cross drainage lines (culvert and cross-drain checks), and what to do with a given plot. | Civil engineer, hiring manager |
| 1.6 | Minor | Marsh cells are counted twice (land cover score 5 and distance-to-water score 5). Acceptable for a screening model but should be stated. | Reviewer |
| 1.7 | Minor | Earlier note said OpenStreetMap could not be used. Overture Maps (which redistributes OpenStreetMap roads) is reachable, so roads can be in the reference result. | Reviewer |

Data checks done for 1.1: Sentinel-2 images from 6, 11 and 16 Dec 2023 (just after Cyclone Michaung) were 80% to 98% cloud or cloud shadow over the study area, so optical flood mapping is not possible. Sentinel-1 radar and the bare-earth FABDEM could not be reached from the machine that builds the kit. So validation uses localities that Wikipedia and news reports name as flooded in 2015 or 2023 (see `data/flood_reports.csv`).

## Round 1: fixes

| # | Fix |
|---|---|
| 1.1 | Added `data/flood_reports.csv`: 11 localities named as flooded in 2015 or Dec 2023 by Wikipedia, Deccan Herald, Citizen Matters and Business Standard, with coordinates from Wikipedia. New `scripts/05_validate.py` checks a 750 m circle around each one and reports **lift** and **AUC**, both against all land and against built-up land only (reports only come from places where people live, so built-up only is the fairer test). It also tests each raw layer on its own. |
| 1.2 | Rivers and flow are now worked out on a bigger "hydrology" box (79.85 to 80.32 E, 12.75 to 13.20 N, two more DEM tiles), then cut to the map. The map box moved west to 80.04 E so Mudichur, Perungalathur and Chembarambakkam lake are inside. Map land area is now 661 km2. |
| 1.3 | Tested **HAND** (height above nearest drainage) as planned. It **failed the validation** (AUC 0.42 to 0.50 whichever river network was used), because the DEM's stated vertical accuracy (under 4 m, LE90, Copernicus DEM spec) is bigger than most HAND differences in a city this flat. Plain elevation did better (AUC 0.60). So elevation stays, but from a **ground estimate** of the DEM (lowest value in 150 m, then smoothed) to strip building heights. HAND is still computed and tested in `05_validate.py` so Adhavan can repeat the test. |
| 1.3b | DEM-derived drainage lines at 1 km2 were mostly noise in the city (AUC under 0.5). Replaced with **mapped rivers, canals and streams** from OpenStreetMap (via Overture Maps), and added mapped lakes, tanks (eris) and ponds to the WorldCover water. These are what an engineer would actually use. |
| 1.3c | New factor set and AHP: elevation 0.38, distance to rivers/canals 0.22, distance to lakes/tanks 0.22, land cover 0.12, slope 0.06 (CR 0.006). Slope was cut from 0.16 because in this flat city it is mostly DEM error (its AUC was below 0.5). |
| 1.4 | Area statistics now count land only. Lakes, tanks and marsh (30 km2) are shown in blue and left out of the percentages. |
| 1.5 | New `scripts/06_civil_checks.py`: road exposure by flood class (Overture roads), road-river crossings ranked by upstream catchment area (rational method logic: bigger catchment, bigger design flood), and a site screening table with a suggested action per class. New `civil_engineering_map.png`. |
| 1.7 | Roads and water now come from Overture Maps (reachable), with OpenStreetMap credit on the maps. |

**Round 1 result:** validation AUC went from 0.46 (first HAND attempt) to **0.64** (all land) and 0.62 (built-up only); flooded localities are **1.75 times** as likely to be marked High or Very high as land in general (49% vs 28%). The eastern low basin (Velachery, Pallikaranai, Taramani, Perungudi, Saidapet) is picked out well. The western suburbs (Mudichur, Perungalathur, Tambaram, Anakaputhur, airport) are **missed**: they flooded from Adyar overflow and lake/tank releases in extreme rain, which a terrain-only screening map cannot see.

**Honesty note:** validation was used to choose between options (HAND or elevation, DEM or mapped rivers), so the AUC is a little flattering. Only 11 places were used. A truly independent test needs new data, for example flood reports from another year.

## Round 2 (29 Dec 2026): findings

| # | Severity | Finding |
|---|---|---|
| 2.1 | Major | **False road-river crossings.** 54 of the 222 "crossings" are the elevated Chennai Port-Maduravoyal Expressway, which runs along the Cooum river and crosses its mapped line again and again. An engineer would laugh at a culvert list like that. |
| 2.2 | Major | **Rings around tiny ponds.** 787 of the 1,092 mapped tanks and ponds are under 2 ha (together only 3.6 of 166 km2 of water), yet each one draws a High halo because distance-to-water treats a 0.5 ha pond like a 300 ha tank. That inflates risk in the western suburbs with random circles. |
| 2.3 | Moderate | **The ground filter flattens hills as well as buildings.** Taking the lowest value in 150 m everywhere also shaves small hills such as St. Thomas Mount and the Pallavaram hills. It should only be applied where WorldCover says built-up (or trees), which is where the surface model is inflated. |
| 2.4 | Moderate | **The validation itself was not stress-tested.** The 750 m circle is a choice; if the result flips at 500 m or 1,000 m it is not trustworthy. And the AHP weights were never compared with simple equal weights on the validation, so there is no evidence the AHP step adds anything. |
| 2.5 | Moderate | **The QGIS guide describes the old method** (absolute elevation from the raw DEM, DEM-derived 1 km2 streams, no validation, no civil engineering part). Adhavan cannot follow it to the current reference result. |
| 2.6 | Minor | Site screening uses locality centres labelled as "sites", which could be read as real plots. They should be clearly marked as illustrative. |

## Round 2: fixes

| # | Fix |
|---|---|
| 2.1 | A crossing now has to cut across the river at 30 degrees or more, and points within 150 m count as one crossing (two carriageways, two banks). Crossings fell from 270 raw intersections to **116**; the expressway-along-the-Cooum points are gone. The top of the priority list is now the Adyar bridges (Kotturpuram, Anna Salai, Jafferkhanpet), which is what a Chennai engineer would expect. |
| 2.2 | Lakes, tanks and marsh smaller than **2 ha** are left out of distance-to-water (436 of 2,474 patches kept). The ring artefacts are gone. |
| 2.3 | The building filter now runs only on built-up cells; hills keep their DEM height. |
| 2.4 | Validation now reports three circle sizes (500, 750, 1,000 m) and compares AHP with equal weights. Result is stable: AUC 0.66 at all three sizes, lift about 2.0. **Equal weights score about the same (0.67 to 0.70)**, so with only 11 places the AHP weights cannot be shown to beat simple equal weights. The kit keeps AHP (it is the standard, explainable method) and says this plainly. |
| 2.5 | Guide rewritten for the current method (see Round 3 for its check). |
| 2.6 | Example sites are labelled "illustrative, locality centre". Cooum river name translated in the crossing list. |

**Round 2 result:** AUC 0.662 (all land), 0.633 (built-up only); 40.5% of flood-report land is High or Very high vs 19.6% of all land (lift 2.06). 25% of built-up land (83 km2) is High or Very high; 41 road-river crossings are priority A.

## Round 3 (29 Dec 2026): findings

| # | Severity | Finding |
|---|---|---|
| 3.1 | Major | `scripts/run_all.sh` still calls the deleted map script and skips validation and the civil checks. A fresh rerun would stop with an error, and Adhavan would lose faith in the kit at the first step. |
| 3.2 | Moderate | `requirements.txt` misses `pyarrow`, which the download script needs for the Overture data. |
| 3.3 | Moderate | `README.md` and `GUIDE.html` still describe the first version (old method, old numbers). |
| 3.4 | Moderate | After three rounds of changes, nothing proves the numbers printed in the guide match the outputs. One stale number in an interview ("you said 27%, your table says 20%") is enough to sink credibility. |
| 3.5 | Minor | The kit has no resume lines, so Adhavan might over-claim. Bullets should only state what the outputs show and what he will have done himself. |

## Round 3: fixes

| # | Fix |
|---|---|
| 3.1 | `run_all.sh` now runs all eight steps in order. |
| 3.2 | `requirements.txt` lists `pyarrow` and `markdown`. |
| 3.3 | README rewritten; `GUIDE.html` is now rebuilt automatically from `GUIDE.md` by step 8. |
| 3.4 | New `scripts/08_check_guide_numbers.py` compares 24 results quoted in the guide with the output tables and fails if any differ. All 24 match. |
| 3.5 | README has three resume lines, worded only from the outputs, to be used after Adhavan has done the work himself. |

**Fresh-copy rerun:** the kit was copied without `data/processed` or `outputs` and rebuilt with `run_all.sh` (about 1 minute). Every result table came out byte-for-byte the same as the kit's, and the guide check passed.

## Round 4 (29 Dec 2026): findings

| # | Severity | Finding and fix |
|---|---|---|
| 4.1 | Minor | The validation script called AUC above 0.7 "useful", while the map scores 0.66. Wording now says 0.6 to 0.7 is modest and above 0.7 good, and the guide's interview answer calls 0.66 modest. Better that Adhavan says it first than an interviewer. |

Also checked in this round, with nothing to change: every QGIS tool named in the guide exists under that name in QGIS 3.34 (Merge, Warp, r.neighbors, Rasterize, Polygonize, Extract by expression, Merge vector layers, r.watershed, Proximity, Reclassify by table, Zonal histogram, Statistics by categories, Line intersections, Sample raster values); the guide's extents and grid sizes match `01_prepare_inputs.py`; the per-place verdicts match `validation_localities.csv`.

**Round 4 found nothing significant, so the review stops here.**

## What is still open (known limits, not bugs)

- The map misses suburbs that flood from Adyar and tank overflow (Mudichur, Perungalathur, Tambaram, Anakaputhur, the airport). Fixing that needs a hydraulic model with tank release data.
- Validation rests on 11 reported places and was used to choose between options, so AUC 0.66 is slightly flattering.
- Catchments of the largest rivers are cut off at the hydrology box edge (read them as "at least").
- Next upgrades on Adhavan's laptop: Sentinel-1 radar flood extent of Dec 2023 (Copernicus Browser, free account) for a proper test, and FABDEM (bare-earth DEM) instead of the building filter.

---

# Second review (requested 29 Dec 2026): three more rounds, each from a new angle

## Round 5: a hiring manager for GIS / infrastructure-planning roles reads the resume lines

| # | Severity | Finding |
|---|---|---|
| 5.1 | Major | **The resume lines read like a methods section.** "AHP (consistency ratio 0.006)" and "AUC 0.66" mean nothing to most recruiters and invite questions he may fumble. A planning manager wants: what area, what decision it supports, what it found. |
| 5.2 | Major | **One set of lines for every job.** A GIS analyst role, an infrastructure-planning role and a project-controls role care about different parts of the same project. |
| 5.3 | Moderate | **Nothing to show.** There is no one-page summary for his portfolio site, LinkedIn or an interview table, and the maps exist only as PNG (no print PDF). |
| 5.4 | Moderate | **No keyword list.** Applicant tracking systems filter on words like QGIS, raster analysis, multi-criteria analysis, hydrology. He also needs to know which words he can claim only if he runs the Python scripts himself. |
| 5.5 | Minor | The project has no short title an employer would remember. "Flood susceptibility kit" is our name, not his. |

### Round 5 fixes

| # | Fix |
|---|---|
| 5.1, 5.2, 5.5 | New `RESUME_AND_INTERVIEW.md`: a project title ("Flood-risk screening of south Chennai for roads, drainage and site planning"), plain-language resume lines for three target roles (GIS analyst; infrastructure/urban planning; planning and project controls/QS), a 60-second spoken pitch, and three tough questions including "Did you do this yourself?". Method jargon (AUC, consistency ratio) moved out of the bullets into the interview answers. The README's old lines point here now. |
| 5.3 | New `outputs/project_one_pager.png` and `.pdf` (A4, built only from the output tables) for a portfolio site, LinkedIn or the interview table. Both maps are now also saved as print PDFs. |
| 5.4 | Keyword list for job portals, split into words he can claim after the QGIS work and words he can claim only if he also runs the Python scripts. |
| extra | `08_check_guide_numbers.py` now also checks the numbers quoted in `RESUME_AND_INTERVIEW.md`, so a resume line can never drift away from the results. |

## Round 6: Adhavan follows the QGIS guide cold on his laptop

Walked through every step of `GUIDE.md` as a first-time QGIS user would, checking each tool's real parameter names and each expression against what the Python reference does.

| # | Severity | Finding |
|---|---|---|
| 6.1 | Major | **The sea leaks into two steps.** In B5 the "lowest value within 150 m" filter runs on a DEM that still contains the sea, so built-up land near the beach takes the sea's height and looks lower (riskier) than in the reference. In C2 the WorldCover water polygons include the Bay of Bengal itself, so "distance to lakes and tanks" would measure distance to the sea and paint the whole coast red. The Python version removes the sea first; the guide did not. |
| 6.2 | Major | **A formula that will fail.** In I2 the guide uses the field `accum_1`, but QGIS's *Sample raster values* names its new field `SAMPLE_1` unless you change the prefix. A beginner gets "field not found" and is stuck. |
| 6.3 | Moderate | **The 2 ha rule is applied differently.** The guide filters tanks and WorldCover water by size separately and then merges; the script merges first and then measures each joined patch. A 1.5 ha patch touching a 1 ha tank is kept by one and dropped by the other. |
| 6.4 | Moderate | **GRASS tools may not be visible.** In QGIS 3.34 r.neighbors and r.watershed only appear if the *GRASS GIS provider* plugin is enabled. The guide never says so. |
| 6.5 | Moderate | **No way to tell if you are on track.** Most parts have no "you should now see" check, there is no troubleshooting list, no glossary, and no guidance on how close his numbers must be to the reference. |
| 6.6 | Moderate | **The reclassification tables in the guide are typed by hand.** Nothing proves they match the limits the scripts use; one typo would silently change his map. |

### Round 6 fixes

| # | Fix |
|---|---|
| 6.1 | New step B5 removes the sea from all four rasters first, using two land-only polygons that `01_prepare_inputs.py` now writes (`study_area.gpkg`, and new `hydro_study_area.gpkg`). The building filter (now B6) and the water layer (C2) use the `_land` rasters, exactly like the Python version. |
| 6.2 | I2 and I3 now tell him to set the *Output column prefix* (`accum_`, `class_`, ...) and name the default `SAMPLE_` so the field names in the formulas exist. |
| 6.3 | C2 now joins tanks and WorldCover water first (*Merge*, *Dissolve*, *Multipart to singleparts*) and then keeps patches of 2 ha or more, which is what the script does. |
| 6.4 | New A5: enable the GRASS GIS provider plugin and test for r.watershed. New A6: how layer names work in the Raster Calculator, and the habit of checking each layer. A time plan (four evenings). |
| 6.5 | "Check" lines with expected values after B5, B6, C2, C4, C5 and F1. New Part L: how close his numbers must be (for example class areas within ±3 points, lift 1.7 to 2.4), a troubleshooting table of nine common problems, and a glossary. |
| 6.6 | `08_check_guide_numbers.py` now reads the five reclassification tables, the weights in the F1 expression and the class breaks straight out of `GUIDE.md` and compares them with the scripts. All match. |

QGIS itself could not be installed on the machine that built the kit, so the guide was checked by reading each tool's parameters and by matching every expression and table to the Python reference, not by clicking through QGIS. The first time Adhavan runs it, anything that behaves differently should be added to Part L.

## Round 7: a senior civil / drainage engineer checks the method and the road and crossing outputs

| # | Severity | Finding |
|---|---|---|
| 7.1 | Major | **"High" has no physical meaning.** The classes are equal slices of a weighted score. An engineer asks "what does High mean on the ground?" and the kit cannot answer: typical ground level, distance to a river or tank, how much of it is built up. |
| 7.2 | Major | **DEM heights could end up in a design.** The site screening table prints "ground level 4.8 m". Those heights are satellite values (EGM2008 geoid, error under 4 m), not levels against a survey benchmark. Nothing stops someone using them to fix a plinth level. |
| 7.3 | Major | **Catchment area is meaningless on canals.** Buckingham Canal and similar canals are flat, tidal and joined to several outfalls, so a DEM flow-accumulation number there says nothing about design flow. Six priority-A crossings are on canals or creeks. |
| 7.4 | Moderate | **Flyovers and bridges are counted as flooded road.** Road exposure counts every road segment in risky land, including elevated roads and bridges, which do not flood. Overture marks bridges; the kit ignores the flag. |
| 7.5 | Moderate | **What happens after the priority list is not said.** An engineer needs the next step for a priority-A crossing (inspect for silting and blockage, then check opening capacity with design rainfall), and needs to know that catchments below controlled tanks such as Chembarambakkam overstate the natural peak flow. |
| 7.6 | Moderate | **Coast and tide are missing from the limits.** High tide and storm surge back up the Adyar mouth, Buckingham Canal and Okkiyam Maduvu, so drains near the coast cannot empty. The map does not model this, and the guide does not say so. |

### Round 7 fixes

| # | Fix |
|---|---|
| 7.1 | New `outputs/class_profile.csv` and a table in guide F4: "Very high" typically means land about 2.4 m above sea level, about 190 m from a river or canal and 160 m from a tank; "Very low" means about 33 m, 2.7 km from a river. Now every class can be explained in site terms. |
| 7.2 | The site screening column is now `approx_dem_level_m_not_for_design`, and the guide (I3) says plainly that plinth, road and drain levels come from a site survey tied to a Survey of India benchmark, and flood levels from local records. |
| 7.3 | Canal crossings no longer get a catchment number and are ranked by flood class only (at most priority B), with a note to use drainage records. Priority A crossings fell from 41 to **36**, all on rivers and streams, still led by the Adyar bridges. |
| 7.4 | Roads were downloaded again with Overture's bridge flags. **171 km** of bridge and flyover deck is now left out of road exposure. Major road in High or Very high land fell from 260 km to **194 km**: the old figure overstated it by about a third. Resume lines and the one-pager use the new number. |
| 7.5 | Guide I2 now says what an engineer does next with a priority A crossing (inspect for silt and blockage, get the opening size, estimate the design flood with IMD rainfall intensity data, compare), and warns that controlled tanks such as Chembarambakkam change the flow below them. Each crossing carries a `catchment_note`. |
| 7.6 | Tide and storm surge (Adyar mouth, Buckingham Canal, Okkiyam Maduvu) and tank releases are now in the stated limits. |
| extra | The number check now also covers the class profile table and reads crossing priorities by column name. |

**Second review, fresh-copy rerun:** the kit was copied without `data/processed` or `outputs` and rebuilt with `run_all.sh`. All 12 result tables came out byte-for-byte the same, and every number, table, weight and class break quoted in the guide and the resume file passed the automatic check.

**Still open after seven rounds (known limits, not bugs):** western suburbs flooded by river and tank overflow are missed (needs a hydraulic model); the test rests on 11 reported places; DEM heights carry a 4 m error; tide, storm surge and tank releases are not modelled; the guide has been checked against the tools' documented parameters but not yet clicked through in QGIS, so Adhavan's first run should add anything that behaves differently to Part L.
