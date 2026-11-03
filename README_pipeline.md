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
```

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
