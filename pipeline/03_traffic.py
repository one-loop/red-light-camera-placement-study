"""
03_traffic.py  —  traffic volume for every intersection in the universe.

MAIN: the 2006 city traffic study (1,279 mid-block counts, two-way totals,
      counted Feb 2006 - Jun 2007, before most cameras).
      For each street of an intersection, take the nearest 2006 count on a
      street with the same cleaned name, within 800 m.
        traffic_main = the busier street's count
        traffic_sum  = busier + second street, when both have a count

ROBUSTNESS: the modern daily file (2022-2026). Each segment is ONE direction,
      so the two directions of a block are paired (same road, same two end
      streets) and added. Each segment's volume is its mean over all days.
      A street's volume at an intersection = mean of the segments that start
      or end there (within 75 m); else the nearest segment within 800 m.

WRITES
  data_work/traffic.csv     one row per intersection_id
"""

import glob
import os

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from common import CRS, DATA, WGS, WORK, clean_name

MAX_M = 800
ENDPOINT_M = 75

uni = gpd.read_file(os.path.join(WORK, "universe.gpkg"))
cams = gpd.read_file(os.path.join(WORK, "cameras.gpkg"))
uni["streets_list"] = uni["streets"].str.split("|")
ux, uy = uni.geometry.x.to_numpy(), uni.geometry.y.to_numpy()


def nearest_by_street(points, name_col, value_col, radius):
    """For every (intersection, street name): nearest point on that street.
    Returns DataFrame intersection_id, street, value, dist."""
    trees = {}
    for name, g in points.groupby(name_col):
        trees[name] = (cKDTree(np.c_[g.geometry.x, g.geometry.y]), g[value_col].to_numpy())
    rows = []
    for i, r in enumerate(uni.itertuples()):
        for st in r.streets_list:
            if st not in trees:
                continue
            tree, vals = trees[st]
            d, j = tree.query([ux[i], uy[i]])
            if d <= radius:
                rows.append((r.intersection_id, st, vals[j], d))
    return pd.DataFrame(rows, columns=["intersection_id", "street", "volume", "dist"])


def per_intersection(long, prefix):
    """Busier street, sum of the two busiest, and distance of the busier."""
    long = long.sort_values(["intersection_id", "volume"], ascending=[True, False])
    top = long.groupby("intersection_id").head(2)
    g = top.groupby("intersection_id")
    out = pd.DataFrame({
        f"{prefix}_main": g["volume"].first(),
        f"{prefix}_main_street": g["street"].first(),
        f"{prefix}_dist_m": g["dist"].first().round(0),
        f"{prefix}_n_streets": g["volume"].size(),
    })
    out[f"{prefix}_sum"] = g["volume"].sum().where(out[f"{prefix}_n_streets"] == 2)
    return out


# ---------------------------------------------------------------- 2006

f06 = sorted(glob.glob(os.path.join(DATA, "Average_Daily_Traffic_Counts_-_2006_Study*.csv")))[-1]
t06 = pd.read_csv(f06)
t06.columns = [c.strip() for c in t06.columns]
t06["volume"] = pd.to_numeric(t06["Total Passing Vehicle Volume"].astype(str)
                              .str.replace(",", ""), errors="coerce")
t06["street"] = t06["Street"].map(clean_name)
t06 = t06.dropna(subset=["volume", "Latitude", "Longitude"])
t06 = gpd.GeoDataFrame(t06, geometry=gpd.points_from_xy(t06["Longitude"], t06["Latitude"]),
                       crs=WGS).to_crs(CRS)
known = set().union(*uni["streets_list"])
print(f"2006 study: {len(t06):,} counts on {t06.street.nunique()} streets; "
      f"{t06.street.isin(known).mean():.0%} of counts are on a street name found in the universe")
unmatched = t06.loc[~t06.street.isin(known), "Street"].value_counts()
if len(unmatched):
    print("  2006 street names with no universe match (top 15):",
          ", ".join(f"{k} ({v})" for k, v in unmatched.head(15).items()))

long06 = nearest_by_street(t06, "street", "volume", MAX_M)
tr = per_intersection(long06, "t06")


# ---------------------------------------------------------------- modern

fmod = os.path.join(DATA, "Average_Daily_Traffic_Counts_20260920.csv")
cache = os.path.join(WORK, "modern_segments.csv")
if os.path.exists(cache):
    seg = pd.read_csv(cache)
else:
    print("Reading the 2.3M-row modern file (about a minute)...")
    m = pd.read_csv(fmod, usecols=["timestamp", "segmentid", "roadname", "direction",
                                   "fromsegment", "tosegment", "vehiclecount",
                                   "startlat", "startlon", "endlat", "endlon",
                                   "midpointlat", "midpointlon"], low_memory=False)
    m["v"] = pd.to_numeric(m["vehiclecount"].astype(str).str.replace(",", ""), errors="coerce")
    first = m.drop_duplicates("segmentid").set_index("segmentid")
    agg = m.groupby("segmentid")["v"].agg(["mean", "size"])
    seg = first[["roadname", "direction", "fromsegment", "tosegment", "startlat",
                 "startlon", "endlat", "endlon", "midpointlat", "midpointlon"]].join(agg)
    seg = seg.rename(columns={"mean": "v_mean", "size": "n_days"}).reset_index()
    seg.to_csv(cache, index=False)

seg["road"] = seg["roadname"].map(clean_name)
seg["ends"] = [" | ".join(sorted([clean_name(a), clean_name(b)]))
               for a, b in zip(seg["fromsegment"], seg["tosegment"])]
pair = seg.groupby(["road", "ends"]).agg(two_way=("v_mean", "sum"), n_dirs=("v_mean", "size"))
seg = seg.join(pair, on=["road", "ends"])
print(f"modern file: {len(seg):,} one-direction segments; "
      f"{(seg.n_dirs == 2).mean():.0%} paired with the opposite direction "
      f"(unpaired = one-way street or missing direction; kept as one direction)")

for end in ("start", "end", "midpoint"):
    p = gpd.GeoSeries(gpd.points_from_xy(seg[f"{end}lon"], seg[f"{end}lat"]), crs=WGS).to_crs(CRS)
    seg[f"{end}_x"], seg[f"{end}_y"] = p.x.to_numpy(), p.y.to_numpy()

# one value per two-way block: keep a single row per (road, ends)
blocks = seg.drop_duplicates(["road", "ends"])
rows = []
by_road = {r: g for r, g in blocks.groupby("road")}
for i, r in enumerate(uni.itertuples()):
    for st in r.streets_list:
        g = by_road.get(st)
        if g is None:
            continue
        d_end = np.minimum(np.hypot(g.start_x - ux[i], g.start_y - uy[i]),
                           np.hypot(g.end_x - ux[i], g.end_y - uy[i]))
        at = d_end <= ENDPOINT_M
        if at.any():
            rows.append((r.intersection_id, st, g.loc[at, "two_way"].mean(), float(d_end[at].min())))
        else:
            d_mid = np.hypot(g.midpoint_x - ux[i], g.midpoint_y - uy[i])
            j = int(np.argmin(d_mid))
            if d_mid.iloc[j] <= MAX_M:
                rows.append((r.intersection_id, st, g["two_way"].iloc[j], float(d_mid.iloc[j])))
longmod = pd.DataFrame(rows, columns=["intersection_id", "street", "volume", "dist"])
tr = tr.join(per_intersection(longmod, "tmod"), how="outer")


# ---------------------------------------------------------------- write

out = uni[["intersection_id"]].merge(tr, left_on="intersection_id", right_index=True, how="left")
out["log_t06"] = np.log(out["t06_main"])
out["log_t06_sum"] = np.log(out["t06_sum"])
out["log_tmod"] = np.log(out["tmod_main"])
out.to_csv(os.path.join(WORK, "traffic.csv"), index=False)


# ---------------------------------------------------------------- report

camset = set(cams.loc[cams.status == "treated", "intersection_id"].dropna().astype(int))
out["camera"] = out["intersection_id"].isin(camset)
print()
print("COVERAGE (an intersection has a count within 800 m on one of its streets)")
for col, lab in (("t06_main", "2006 study"), ("tmod_main", "modern")):
    has = out[col].notna()
    print(f"  {lab:<11}: {has.mean():.1%} of {len(out):,} intersections | "
          f"cameras {has[out.camera].mean():.1%} of {out.camera.sum()} | "
          f"no camera {has[~out.camera].mean():.1%}")
print(f"  2006, both streets counted (for traffic_sum): {out.t06_sum.notna().mean():.1%}")
print(f"  2006 distance to the count used: median {out.t06_dist_m.median():.0f} m, "
      f"within 200 m: {(out.t06_dist_m <= 200).mean():.0%}")
print()
print("SANITY: camera intersections should be busier")
for col in ("log_t06", "log_tmod"):
    a, b = out.loc[out.camera, col].dropna(), out.loc[~out.camera, col].dropna()
    print(f"  {col}: camera mean {np.exp(a.mean()):,.0f} vs no-camera {np.exp(b.mean()):,.0f} "
          f"cars/day (geometric means)")
both = out[["log_t06", "log_tmod"]].dropna()
print(f"  2006 vs modern at the same intersections: log correlation "
      f"{both.corr().iloc[0, 1]:.2f} (n = {len(both):,})")
