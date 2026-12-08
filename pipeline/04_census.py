"""
04_census.py  —  neighborhood around every intersection.

For a circle around each intersection (1/4 mile main, 1/2 mile robustness),
each census tract contributes in proportion to the share of the tract's
area inside the circle. Counts are apportioned first, then divided:

    pct_poverty = sum(share * pov_below) / sum(share * pov_universe)

Median income cannot be added up, so it is a weighted average of tract
medians, weighted by share * households (an approximation).

Vintages: Census 2000 (main) and ACS 2005-09 (robustness), both on the
2000 tract map. Also attaches the community area and the 2003 ward (map in force May 2003 - May 2015).

WRITES
  data_work/census.csv      one row per intersection_id
"""

import os

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import wkt

from common import CENSUS, CRS, DATA, HALF_MILE, QUARTER_MILE, WGS, WORK

uni = gpd.read_file(os.path.join(WORK, "universe.gpkg"))[["intersection_id", "geometry"]]

VINTAGES = {"c00": "census2000_tracts.gpkg", "a09": "acs2009_tracts.gpkg"}
RADII = {"q": QUARTER_MILE, "h": HALF_MILE}
COUNTS = ["pop_total", "race_total", "nh_black", "nh_white", "hispanic",
          "pov_universe", "pov_below", "hh_total", "hh_owner_no_car", "hh_renter_no_car"]


def apportion(tracts, radius, tag):
    tracts = tracts.copy()
    tracts["tract_area"] = tracts.area
    buf = uni.copy()
    buf["geometry"] = buf.buffer(radius)
    pieces = gpd.overlay(buf, tracts, how="intersection", keep_geom_type=True)
    pieces["share"] = pieces.area / pieces["tract_area"]
    for c in COUNTS:
        pieces[c] = pieces[c] * pieces["share"]
    # median income: weight = apportioned households, only where a median exists
    has_inc = pieces["median_hh_income"].notna()
    pieces["inc_w"] = np.where(has_inc, pieces["hh_total"], 0.0)
    pieces["inc_x"] = np.where(has_inc, pieces["median_hh_income"] * pieces["hh_total"], 0.0)
    s = pieces.groupby("intersection_id")[COUNTS + ["inc_w", "inc_x"]].sum()
    out = pd.DataFrame(index=s.index)
    out[f"pct_poverty_{tag}"] = s["pov_below"] / s["pov_universe"]
    out[f"pct_black_{tag}"] = s["nh_black"] / s["race_total"]
    out[f"pct_hispanic_{tag}"] = s["hispanic"] / s["race_total"]
    out[f"pct_white_{tag}"] = s["nh_white"] / s["race_total"]
    out[f"pct_no_car_{tag}"] = (s["hh_owner_no_car"] + s["hh_renter_no_car"]) / s["hh_total"]
    out[f"median_income_{tag}"] = s["inc_x"] / s["inc_w"].replace(0, np.nan)
    out[f"pop_{tag}"] = s["pop_total"]
    return out.replace([np.inf, -np.inf], np.nan)


parts = []
for v, fname in VINTAGES.items():
    tr = gpd.read_file(os.path.join(CENSUS, fname)).to_crs(CRS)
    tr = tr[tr["pop_total"] > 0].copy()                     # drops water / empty tracts
    tr.loc[tr["median_hh_income"] <= 0, "median_hh_income"] = np.nan
    for r, dist in RADII.items():
        parts.append(apportion(tr, dist, f"{v}_{r}"))
        print(f"  {v} {r}-mile done")
cen = pd.concat(parts, axis=1)


# ---------------------------------------------------------------- areas

ca = gpd.read_file(os.path.join(WORK, "community_areas.gpkg"))
j = gpd.sjoin_nearest(uni, ca[["community_area", "community", "geometry"]], how="left")
j = j.drop_duplicates("intersection_id").set_index("intersection_id")
cen = cen.join(j[["community_area", "community"]], how="right")

w = pd.read_csv(os.path.join(DATA, "Wards_20261029.csv"))
w = w[pd.to_numeric(w["WARD"], errors="coerce").notna()]
w = gpd.GeoDataFrame(w, geometry=w["the_geom"].map(wkt.loads), crs=WGS).to_crs(CRS)
w["ward_2003"] = w["WARD"].astype(int)
jw = gpd.sjoin_nearest(uni, w[["ward_2003", "geometry"]], how="left")
jw = jw.drop_duplicates("intersection_id").set_index("intersection_id")
cen = cen.join(jw[["ward_2003"]])

cen.index.name = "intersection_id"
cen.reset_index().to_csv(os.path.join(WORK, "census.csv"), index=False)


# ---------------------------------------------------------------- report

print()
print(f"{len(cen):,} intersections; {cen.community_area.nunique()} community areas, "
      f"{cen.ward_2003.nunique()} wards")
main = [c for c in cen.columns if c.endswith("_c00_q")]
print(cen[main].describe().T[["count", "mean", "min", "50%", "max"]].round(3).to_string())
bad = (cen[[c for c in cen.columns if c.startswith("pct_")]] > 1).any(axis=1).sum()
print(f"rows with a share > 100%: {bad}")
low = (cen["pop_c00_q"] < 200).sum()
print(f"intersections with < 200 residents inside 1/4 mile (lakefront, industrial, O'Hare): {low}")
print(f"Census 2000 vs ACS 2005-09 poverty, correlation: "
      f"{cen[['pct_poverty_c00_q', 'pct_poverty_a09_q']].corr().iloc[0, 1]:.2f}")
