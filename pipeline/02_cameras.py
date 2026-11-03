"""
02_cameras.py  —  the outcome: which intersections had a camera by 2011.

INPUTS
  data/camera_history_located.csv   201 intersections that ever had a camera
                                    (CDOT annual reports; see its README)
  data/Red_Light_Camera_Locations_*.csv   300 live cameras with go-live dates
  data_work/intersections_all.gpkg  every merged OSM node, from step 1

WHAT IT DOES
  1. Fixes four problems found when checking the history file:
       - Cicero & I-55 has no coordinates          -> from its portal cameras
       - LaSalle & Kinzie is 2.6 km off            -> from its portal cameras
       - Irving Park & Kilpatrick: portal says 2017, but CDOT lists it in
         2014 and 2015, so the portal date is a re-install -> year unknown
       - Lake & Upper Wacker, Michigan & Ontario: portal dates 2006 / 2008,
         but absent from every CDOT roster before 2018 -> "ambiguous"
  2. Groups the 300 portal cameras into intersections (120 m) and gives each
     history site the earliest go-live date of its portal cameras.
  3. Codes each site (see STATUS below).
  4. Snaps each site to an OSM intersection: both street names within 75 m,
     else both within 150 m, else one name within 75 m. Active sites use the
     city's own coordinates; removed sites use the crash-based estimates.
  5. Writes the final universe: OSM-signalized major-street intersections,
     plus any camera intersection OSM forgot to tag with a signal.

WRITES
  data_work/cameras.gpkg            201 rows, one per camera intersection
  data_work/universe.gpkg           the final list of intersections
  tables/camera_snap_report.csv     how each one snapped, for hand checks
"""

import glob
import os

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from common import CRS, DATA, EXPRESSWAYS, TABLES, WGS, WORK, split_camera_name

SNAP_M = 75
GROUP_M = 120

hist = pd.read_csv(os.path.join(DATA, "camera_history_located.csv"))
portal = pd.read_csv(sorted(glob.glob(os.path.join(DATA, "Red_Light_Camera_Locations_*.csv")))[-1])
portal["go_live"] = pd.to_datetime(portal["GO LIVE DATE"], format="%m/%d/%Y")
assert len(hist) == 201 and len(portal) == 300


# ---------------------------------------------------------------- 1. fixes

def portal_centre(addresses):
    p = portal[portal["INTERSECTION"].isin(addresses)]
    assert len(p) == len(addresses), addresses
    return p["LATITUDE"].mean(), p["LONGITUDE"].mean()


COORD_FIXES = {
    "Cicero & I-55": ["4174 S Cicero Ave", "4213 S Cicero Ave"],
    "Lasalle & Kinzie": ["149 W Kinzie St", "349 N La Salle Dr"],
}
hist["coord_fixed"] = 0
for name, addrs in COORD_FIXES.items():
    i = hist.index[hist["intersection"] == name]
    assert len(i) == 1, name
    hist.loc[i, ["latitude", "longitude"]] = portal_centre(addrs)
    hist.loc[i, "coord_fixed"] = 1

PORTAL_DATE_IS_REINSTALL = {"Irving Park & Kilpatrick"}
AMBIGUOUS = {"Lake & Upper Wacker", "Michigan & Ontario"}
assert hist["latitude"].notna().all()


# ---------------------------------------------------------------- 2. dates

pt = gpd.GeoDataFrame(portal, geometry=gpd.points_from_xy(
    portal["LONGITUDE"], portal["LATITUDE"]), crs=WGS).to_crs(CRS)
xy = np.c_[pt.geometry.x, pt.geometry.y]
pairs = cKDTree(xy).query_pairs(GROUP_M, output_type="ndarray")
from scipy.sparse import coo_matrix
adj = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(xy),) * 2)
_, pt["portal_group"] = connected_components(adj, directed=False)
groups = pt.dissolve("portal_group", aggfunc={"go_live": "min", "INTERSECTION": "count"})
groups = groups.rename(columns={"INTERSECTION": "n_cameras"})
groups["geometry"] = groups.geometry.centroid
print(f"portal: {len(pt)} cameras in {len(groups)} intersections")

hg = gpd.GeoDataFrame(hist, geometry=gpd.points_from_xy(
    hist["longitude"], hist["latitude"]), crs=WGS).to_crs(CRS)

# each portal group belongs to the nearest ACTIVE history site
active = hg[hg["active_2018"] == 1]
d, j = cKDTree(np.c_[active.geometry.x, active.geometry.y]).query(
    np.c_[groups.geometry.x, groups.geometry.y])
groups["hist_idx"] = active.index[j]
groups["hist_dist"] = d
assert groups["hist_idx"].is_unique, "two portal groups claim one history site"
# cameras sit on approaches, so a pair's midpoint can be ~90 m from the corner
assert (groups["hist_dist"] <= 100).all(), groups[groups["hist_dist"] > 60]

hg["portal_first_go_live"] = hg.index.map(groups.set_index("hist_idx")["go_live"])
hg["portal_cameras"] = hg.index.map(groups.set_index("hist_idx")["n_cameras"]).fillna(0).astype(int)
hg["portal_dist_m"] = hg.index.map(groups.set_index("hist_idx")["hist_dist"]).round(0)
assert hg.loc[hg["active_2018"] == 1, "portal_first_go_live"].notna().all()


# ---------------------------------------------------------------- 3. code

def status(r):
    if r["intersection"] in AMBIGUOUS:
        return "ambiguous"
    if r["active_2018"] == 1 and r["intersection"] not in PORTAL_DATE_IS_REINSTALL \
            and r["portal_first_go_live"].year >= 2012:
        return "new_2017_18"
    return "treated"


hg["status"] = hg.apply(status, axis=1)
hg["removed"] = 1 - hg["active_2018"]
hg["go_live_year"] = np.where(
    (hg["status"] == "treated") & (hg["active_2018"] == 1)
    & ~hg["intersection"].isin(PORTAL_DATE_IS_REINSTALL),
    hg["portal_first_go_live"].dt.year, np.nan)
hg["date_note"] = np.select(
    [hg["intersection"].isin(PORTAL_DATE_IS_REINSTALL), hg["removed"] == 1,
     hg["status"] == "ambiguous"],
    ["portal date is a re-install; installed before 2014",
     "removed; install year unknown (before 2012)",
     "portal date conflicts with CDOT rosters"], "")


# ---------------------------------------------------------------- 4. snap

# Where the city publishes real coordinates (active sites), use them; the
# crash-based estimates are kept only for removed sites. (The estimates
# occasionally land on a "Place" one block off, e.g. 47th Pl vs 47th St.)
hg["location_source"] = "crash-based estimate"
gcent = groups.set_index("hist_idx").geometry
has = hg.index.isin(gcent.index)
hg.loc[has, "geometry"] = gcent.reindex(hg.index[has]).values
hg.loc[has, "location_source"] = "portal cameras"
hg.loc[hg["coord_fixed"] == 1, "location_source"] = "portal cameras (fixed)"

nodes = gpd.read_file(os.path.join(WORK, "intersections_all.gpkg"))
# candidates: every real intersection on a major street in the city. The
# signal test is applied after snapping, because a camera site is signalized
# by definition even when OSM is missing the signal tag.
cand = nodes[nodes.in_city & nodes.is_intersection & nodes.arterial]


def node_streets(n):
    st = set(str(n["streets"]).split("|"))
    if "ramp" in st:
        st |= EXPRESSWAYS
    return st


def snap(row, pool, radius, need):
    """Nearest node within radius matching >= need of the site's streets;
    more matched names beat distance."""
    sides = split_camera_name(row["intersection"])
    near = pool[pool.distance(row.geometry) <= radius]
    best = None
    for _, n in near.iterrows():
        st = node_streets(n)
        score = sum(bool(side & st) for side in sides)
        dist = n.geometry.distance(row.geometry)
        if score >= need and (best is None or (-score, dist) < best[0]):
            best = ((-score, dist), n, score, dist)
    return best


out = []
for i, r in hg.iterrows():
    tier = "both names, <=75 m"
    b = snap(r, cand, SNAP_M, 2)
    if b is None:
        tier, b = "both names, <=150 m", snap(r, cand, 2 * SNAP_M, 2)
    if b is None:
        tier, b = "one name, <=75 m", snap(r, cand, SNAP_M, 1)
    rec = {"intersection": r["intersection"], "status": r["status"],
           "removed": r["removed"], "location_source": r["location_source"]}
    if b:
        n = b[1]
        rec.update(node=int(n["node"]), names_matched=b[2], snap_dist_m=round(b[3]),
                   snap_tier=tier, node_streets=n["streets"],
                   osm_signalized=bool(n["signalized"]))
    else:
        rec.update(node=np.nan, names_matched=0, snap_tier="NOT SNAPPED")
    out.append(rec)

snapres = pd.DataFrame(out, index=hg.index)
hg = hg.join(snapres[["node", "names_matched", "snap_dist_m", "snap_tier", "osm_signalized"]])
snapres.to_csv(os.path.join(TABLES, "camera_snap_report.csv"), index=False)

# ---------------------------------------------------------------- universe

# universe = OSM-signalized major intersections + camera nodes OSM missed
uni = cand[cand.signalized].copy()
uni["signal_from_camera"] = 0
extra = cand[cand["node"].isin(hg["node"].dropna()) & ~cand.signalized].copy()
extra["signal_from_camera"] = 1
uni = pd.concat([uni, extra]).sort_values("node").reset_index(drop=True)
uni = uni.rename(columns={"node": "intersection_id"})
uni.to_file(os.path.join(WORK, "universe.gpkg"))
hg = hg.rename(columns={"node": "intersection_id"})

dup = hg["intersection_id"].dropna().duplicated(keep=False)
keep = ["intersection", "match_key", "status", "removed", "removal_wave",
        "go_live_year", "portal_first_go_live", "portal_cameras", "date_note",
        "coord_fixed", "location_source", "portal_dist_m", "intersection_id",
        "names_matched", "snap_dist_m", "snap_tier", "osm_signalized", "geometry"]
hg[keep].assign(portal_first_go_live=hg["portal_first_go_live"].dt.date.astype(str)) \
    .to_file(os.path.join(WORK, "cameras.gpkg"))


# ---------------------------------------------------------------- report

print()
print("STATUS")
print(hg["status"].value_counts().to_string())
print()
print("go_live_year among treated (NaN = removed or re-install):")
print(hg.loc[hg.status == "treated", "go_live_year"].value_counts(dropna=False)
      .sort_index().to_string())
print()
ok = hg["intersection_id"].notna()
print(f"SNAPPED: {ok.sum()} of {len(hg)}")
print(hg["snap_tier"].value_counts().to_string())
print(f"  snap distance median {hg.snap_dist_m.median():.0f} m, max {hg.snap_dist_m.max():.0f} m")
print(f"  camera sites OSM had no signal for (added to universe): "
      f"{(hg.osm_signalized == False).sum()}")
odd = hg[hg.snap_tier != "both names, <=75 m"]
if len(odd):
    print("  check by hand:")
    print(odd[["intersection", "status", "location_source", "snap_tier",
               "snap_dist_m"]].to_string(index=False))
print()
print(f"UNIVERSE: {len(uni):,} intersections "
      f"({uni.signal_from_camera.sum()} added because a camera proves a signal)")
if dup.any():
    print("  WARNING two camera sites on one universe node:")
    print(hg.loc[hg["intersection_id"].isin(hg.loc[dup.index[dup], "intersection_id"]),
                 ["intersection", "intersection_id"]].to_string())

counts = hg["status"].value_counts()
assert counts.get("treated") == 195 and counts.get("new_2017_18") == 4 \
    and counts.get("ambiguous") == 2, counts
