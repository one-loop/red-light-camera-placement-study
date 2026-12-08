# Red-light camera placement: pipeline

Question: among Chicago signalized major-street intersections with similar
traffic, did the ones that got a red-light camera by 2011 sit in poorer or
more minority neighborhoods?

## Run

```bash
.venv/bin/python -m pip install osmnx statsmodels scipy matplotlib geopandas
cd pipeline
../.venv/bin/python 01_intersections.py      # OSM download is cached in data_raw/
../.venv/bin/python 02_cameras.py
../.venv/bin/python 03_traffic.py            # first run reads the 2.3M-row file (~1 min)
../.venv/bin/python 04_census.py
../.venv/bin/python 05_assemble.py
cd ../analysis
for f in 06a_descriptive 06b_strata 06c_logit 06d_robustness; do ../.venv/bin/python $f.py; done
../.venv/bin/python 07a_wards.py             # Milestone 3 main model (~3 min)
../.venv/bin/python 07e_removals.py; ../.venv/bin/python 07m_hispanic_check.py
# Milestone 3 checks and paper tables
cd ../pipeline && ../.venv/bin/python 06_road_features.py   # lanes + ramp terminals (~30 s)
cd ../analysis
../.venv/bin/python 08a_ward_sensitivity.py  # five one-change ward checks
../.venv/bin/python 08b_lanes.py             # balance, lane check, ward x lane match (~2 min)
../.venv/bin/python 08c_ramps.py             # expressway-access test (~1 min)
../.venv/bin/python 08d_paper_tables.py      # full coefficients, Holm, variable dictionary
../.venv/bin/python 08f_traffic_contrasts.py # finite contrasts for traffic and road type
../.venv/bin/python 08g_distribution_tests.py # KS / Mann-Whitney / SMD for all five measures
../.venv/bin/python 08e_latex_tables.py      # LaTeX tables for the paper
# paper: final_paper/latex/camera_placement_paper.tex (Science template)
cd ../final_paper/latex && tectonic camera_placement_paper.tex
```

`pip install` and `tectonic` (first run) need network access; inside a
sandbox they fail with certificate errors.

**Repo on an external or exFAT drive?** macOS writes `._*` files into
`site-packages` there, and Python then fails at start-up with a
`UnicodeDecodeError`. Create the environment on the internal disk instead,
for example `python3 -m venv ~/.venvs/chicago-rlc`, and run the scripts with
`~/.venvs/chicago-rlc/bin/python`.

**Main model from Milestone 3 on.** `helpers.main_ame(s, var)` compares each
corner only with corners in the same 2003 ward (ward fixed effects) and
clusters errors by ward. `helpers.fe_logit(s, [vars], extra=...)` fits the
same model with several variables or interaction terms, and
`helpers.ame_of(r, d, var)` reads off one variable's effect in percentage
points. In subsamples where a control no longer varies (e.g. both streets
major only), pass `controls` from `helpers.common_support(s)`. The 06 scripts
are unchanged and still reproduce the Milestone 2 tables exactly.

`data_raw/igwz-8jzy.geojson` (community areas) comes from
`https://data.cityofchicago.org/resource/igwz-8jzy.geojson?$limit=200`.
If the public Overpass server is busy, step 1 falls back to mirrors.

## Steps

| Step | Does | Output |
|---|---|---|
| 01 | OSM drive network → merge nodes within 15 m → keep signalized (OSM signal ≤ 30 m), ≥ 2 street names, ≥ 1 trunk/primary/secondary/tertiary street | `data_work/intersections_all.gpkg` |
| 02 | 201 ever-camera sites (CDOT reports) + portal go-live dates → status → snap to an intersection | `data_work/cameras.gpkg`, `data_work/universe.gpkg`, `tables/camera_snap_report.csv` |
| 03 | 2006 study counts (main), modern 2022–26 two-way daily mean (robustness) | `data_work/traffic.csv` |
| 04 | ¼- and ½-mile circles, area-weighted census counts, 2000 and ACS 05–09; community area; 2003 ward | `data_work/census.csv` |
| 05 | One row per intersection, summary, maps | `data_work/analysis_table.csv`, `figures/map_*.png` |
| 06a–d | Traffic-band chart, strata comparison, logit + timing, robustness | `tables/6*.csv`, `figures/6*.png` |
| 07a | Main model with ward fixed effects; between- vs within-ward split; observed vs expected cameras by ward and community area; leave one out; alderman alignment (RQ3) | `tables/7a_*.csv`, `figures/7a_*.png` |
| 06 (pipeline) | OSM lanes per major street (two-way/divided/one-way handled), ramp terminals, distance to nearest terminal; coverage audit | `data_work/road_features.csv`, `data_work/ramp_terminals.gpkg`, `tables/8_lane_coverage*.csv` |
| 08a | Ward model with one change at a time (ACS, ½ mile, strict roads, two major roads, count ≤ 200 m) | `tables/8a_ward_sensitivity.csv` |
| 08b | Balance of M2 strata; ward model on lane-complete corners ± lane band; coverage check; exact ward × lane match (rules frozen: ≥ 60% of 184 cameras) | `tables/8b_*.csv` |
| 08c | Expressway-access premises and between/within test with ward bootstrap; ramp map | `tables/8c_*.csv`, `figures/8c_ramp_terminals.png` |
| 08g | Distribution tests and standardized differences for the five measures, raw and at equal traffic | `tables/8g_distribution_tests.csv` |
| 08f | Finite contrasts (average predicted change) for doubling traffic and for both streets major | `tables/8f_traffic_contrasts.csv` |
| 08d–e | Full coefficient tables, Holm for the ward model, variable dictionary; LaTeX tables | `tables/8d_*.csv`, `final_paper/latex/tables/*.tex` |

## Coding decisions (and why)

- **Treated = had a camera by 2011 (195 sites).** Includes the 52 later
  removed: the question is where the city chose to put cameras.
- **Excluded from the main analysis:** 4 sites first equipped 2017–18;
  Lake & Upper Wacker and Michigan & Ontario (portal dates 2006/2008, but in
  no CDOT roster before 2018). Both are tested in 06d.
- **Fixes to `camera_history_located.csv`** (applied in 02, file untouched):
  Cicero & I-55 had no coordinates; LaSalle & Kinzie was 2.6 km off. Both
  now use the portal camera coordinates. Active sites use portal coordinates
  throughout; removed sites keep the crash-based estimates.
- **Irving Park & Kilpatrick:** portal says 2017, CDOT lists it in 2014–15,
  so it's treated with an unknown install year.
- **Install year** is unknown for removed sites (the Internet Archive was
  offline when we tried old copies of the portal file). Timing models use
  the 142 dated sites and drop the undated ones rather than using them as
  controls.
- **"Major street" includes OSM tertiary.** Austin & Addison, Garfield &
  Wentworth and 69th & Wentworth have cameras but are tertiary in OSM. A
  primary/secondary-only universe is a robustness row.
- **Street names:** `pipeline/common.py:clean_name`. "47th Place" stays
  distinct from "47th Street". Congress = Ida B. Wells, LSD = DuSable LSD,
  the MLK spellings, and unnamed expressway ramps = "ramp".
