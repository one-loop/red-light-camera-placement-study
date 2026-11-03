# Red-light camera placement in Chicago

Did Chicago put red-light cameras (2003–2011) in poorer or more minority
neighborhoods, comparing intersections with similar traffic?

**Short answer:** At equal traffic there's no link to poverty or % Black.
Camera corners sit in neighborhoods that are somewhat more Hispanic and more
car-owning. That pattern holds across 14 robustness versions. This describes
where cameras went, not intent: crash history, the city's stated criterion,
can't be observed before 2013.

| Read | What |
|---|---|
| [docs/STUDY_SUMMARY.md](docs/STUDY_SUMMARY.md) | 1–2 page summary of the question, data, method and results |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | full method, expected numbers, and a prompt for an AI agent to reproduce everything |
| [README_pipeline.md](README_pipeline.md) | how to run the code, and the coding decisions |

## Repository layout

```
pipeline/     01–05: intersections, cameras, traffic, census, final table
analysis/     06a–06d: descriptive chart, traffic strata, logit + timing, robustness
docs/         study summary and detailed methodology
tables/       result tables (CSV)
figures/      charts and maps (PNG)
data/code/    team scripts that rebuilt the camera history from CDOT reports
get_census_data.py   downloads the census tract data into census_out/
```

## Data setup

Data is not stored in git. Download the folders from the team Google Drive
and put them in the repo root, so the layout is:

```
data/          camera, traffic, crash and ward CSVs, camera_history*.csv, sources/
census_out/    census2000_tracts.gpkg, acs2009_tracts.gpkg (or run get_census_data.py)
data_raw/      cached OpenStreetMap files; optional, but needed to match our numbers exactly
data_work/     optional: our intermediate outputs, incl. analysis_table.csv
```

Then follow [README_pipeline.md](README_pipeline.md) to rerun.
