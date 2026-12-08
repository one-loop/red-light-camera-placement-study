"""
06_road_features.py  —  lanes and expressway-ramp access for every universe
                        intersection (Milestone 3, plan steps 2 and 4).

Both come from the cached OpenStreetMap drive network
(data_raw/chicago_drive.graphml, downloaded 2026-11-03). The map is a 2026
snapshot: it shows roads as they are now, not as they were in 2003-2011.

LANES (step 2)
  OSM's `lanes` tag counts the marked lanes of a way. On a two-way way it is
  the total for both directions; on a one-way way (one carriageway of a
  divided road, or a one-way street) it is that carriageway only.
  For each universe intersection we rebuild the merged graph exactly as
  01_intersections.py does (15 m), then for each street name at the
  intersection:
    1. take the street's non-ramp edges that touch the merged node;
    2. drop the duplicate directed copy of each two-way segment
       (same OSM way, same two end nodes);
    3. cross-section of a two-way segment = its lanes value;
    4. one-way segments are split by travel direction. If segments run in
       opposite directions (bearings more than 90 degrees apart), the street
       is divided: cross-section = widest carriageway one way + widest the
       other way (twice the tagged one if only one side is tagged). If all
       run the same way, it is a one-way street: cross-section = its lanes.
    5. the street's value = the largest cross-section among its legs
       (a lane drop on one side does not make an arterial a small road).
  A lanes value that lists several numbers ("2;3", or several merged ways)
  takes the largest. Untagged legs stay missing; nothing is imputed except
  the mirror side of a divided road in step 4.
  Per intersection:
    lanes_max          widest major street (trunk..tertiary) at the corner
    lanes_complete     1 if every major street there has a value
    lanes_any          1 if at least one major street has a value
    lane_band3         "1-3" / "4-5" / "6+" from lanes_max (one, two, three or
                       more through lanes per direction, allowing a centre
                       turn lane); fixed from road geometry, not outcomes
    lane_band2         "<=5" / "6+"  (the cut used for exact matching)

RAMP ACCESS (step 4)
  A ramp terminal is a node of the unmerged graph where a `motorway_link`
  edge meets a surface street (primary, secondary, tertiary, unclassified,
  residential, living street, or their non-expressway _link slips). Ramps
  that only join motorways or trunk roads (expressway-to-expressway
  interchanges, Lake Shore Drive) are not terminals. Bridges with no ramp
  share no node with the expressway, so an overpass is not a terminal.
    ramp_dist_m        straight-line distance (metres, UTM 16N) from the
                       merged intersection to the nearest terminal
    log_ramp_dist      ln(max(ramp_dist_m, 25)); 25 m floors the corners
                       that are themselves terminals (merge radius ~ 15-30 m)
    ramp_within_400    1 if a terminal is within 400 m (about 1/4 mile)

WRITES
  data_work/road_features.csv      one row per universe intersection
  data_work/ramp_terminals.gpkg    the terminals, for maps and checks
  tables/8_lane_coverage.csv       coverage by group (no outcome models)
"""

import os
import re

import geopandas as gpd
import numpy as np
import osmnx as ox
import pandas as pd

from common import ARTERIAL, CRS, RAW, TABLES, WORK, clean_name

TOL = 15.0
SURFACE = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
           "primary_link", "secondary_link", "tertiary_link"}
RANK = {"motorway": 0, "trunk": 1, "primary": 2, "secondary": 3,
        "tertiary": 4, "unclassified": 5, "residential": 6}
INV = {v: k for k, v in RANK.items()}


def as_list(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []
    return list(x) if isinstance(x, (list, tuple, set)) else [x]


def parse_lanes(x):
    """Largest number in a lanes value ('4', '2;3', ['2', '4']); NaN if none."""
    nums = []
    for v in as_list(x):
        nums += [float(n) for n in re.findall(r"\d+(?:\.\d+)?", str(v))]
    nums = [n for n in nums if 0 < n <= 12]
    return max(nums) if nums else np.nan


def is_oneway(x):
    v = as_list(x)
    return any(str(o).lower() in ("true", "yes", "1", "-1") for o in v)


G = ox.load_graphml(os.path.join(RAW, "chicago_drive.graphml"))
print(f"OSM graph: {len(G):,} nodes, {G.number_of_edges():,} directed edges, "
      f"created {G.graph.get('created_date', '?')}")
n_tag = sum(1 for *_, e in G.edges(data=True) if not np.isnan(parse_lanes(e.get("lanes"))))
print(f"  directed edges with a usable lanes tag: {n_tag:,} of {G.number_of_edges():,} "
      f"({n_tag / G.number_of_edges():.1%})")
Gp = ox.project_graph(G, to_crs=f"EPSG:{CRS}")


# ================================================================ ramp terminals
term = []
for n in Gp.nodes:
    hws = set()
    for u, v, e in list(Gp.in_edges(n, data=True)) + list(Gp.out_edges(n, data=True)):
        hws |= {str(h) for h in as_list(e.get("highway"))}
    if "motorway_link" in hws and hws & SURFACE:
        d = Gp.nodes[n]
        term.append({"osm_node": n, "x": d["x"], "y": d["y"],
                     "surface": "|".join(sorted(hws & SURFACE))})
term = gpd.GeoDataFrame(term, geometry=gpd.points_from_xy([t["x"] for t in term],
                                                          [t["y"] for t in term]), crs=CRS)
term.to_file(os.path.join(WORK, "ramp_terminals.gpkg"))
print(f"ramp terminals (motorway_link meets a surface street): {len(term):,}")


# ================================================================ lanes
Gc = ox.consolidate_intersections(Gp, tolerance=TOL, rebuild_graph=True,
                                  dead_ends=False, reconnect_edges=True)
uni = gpd.read_file(os.path.join(WORK, "universe.gpkg"))
missing = [i for i in uni.intersection_id if i not in Gc.nodes]
assert not missing, f"{len(missing)} universe nodes not in the rebuilt graph"
dxy = np.hypot(uni.x - [Gc.nodes[i]["x"] for i in uni.intersection_id],
               uni.y - [Gc.nodes[i]["y"] for i in uni.intersection_id])
assert dxy.max() < 0.01, "rebuilt graph does not reproduce the universe coordinates"
print(f"rebuilt merged graph: {len(Gc):,} nodes; all {len(uni):,} universe nodes found "
      "at identical coordinates")


def bearing(u, v):
    a, b = Gc.nodes[u], Gc.nodes[v]
    return np.degrees(np.arctan2(b["x"] - a["x"], b["y"] - a["y"])) % 360


def street_lanes(n):
    """{clean street name: (class, cross-section lanes or NaN)} at merged node n."""
    segs = {}
    for u, v, e in list(Gc.in_edges(n, data=True)) + list(Gc.out_edges(n, data=True)):
        hws = [str(h) for h in as_list(e.get("highway"))]
        if all(h.endswith("_link") for h in hws):
            continue
        rank = min(RANK.get(h, 9) for h in hws)
        for nm in as_list(e.get("name")):
            c = clean_name(nm)
            if not c:
                continue
            key = (c, frozenset((u, v)), str(e.get("osmid")))
            if key in segs and not segs[key]["oneway"]:
                continue                                   # mirror of a two-way segment
            segs[key] = {"street": c, "rank": rank, "lanes": parse_lanes(e.get("lanes")),
                         "oneway": is_oneway(e.get("oneway")),
                         "bearing": bearing(u, v) if u != v else np.nan}
    out = {}
    for c in {k[0] for k in segs}:
        ss = [s for k, s in segs.items() if k[0] == c]
        rank = min(s["rank"] for s in ss)
        cross = [s["lanes"] for s in ss if not s["oneway"]]
        ow = [s for s in ss if s["oneway"] and not np.isnan(s["bearing"])]
        divided = False
        if ow:
            b0 = ow[0]["bearing"]
            same = [s for s in ow if min(abs(s["bearing"] - b0), 360 - abs(s["bearing"] - b0)) <= 90]
            opp = [s for s in ow if s not in same]
            la = np.nanmax([s["lanes"] for s in same]) if any(~np.isnan([s["lanes"] for s in same])) else np.nan
            lb = (np.nanmax([s["lanes"] for s in opp])
                  if opp and any(~np.isnan([s["lanes"] for s in opp])) else np.nan)
            if opp:
                divided = True
                if np.isnan(la) and np.isnan(lb):
                    cross.append(np.nan)
                elif np.isnan(la) or np.isnan(lb):
                    cross.append(2 * np.nanmax([la, lb]))
                else:
                    cross.append(la + lb)
            else:
                cross.append(la)
        vals = [x for x in cross if not np.isnan(x)]
        out[c] = (INV.get(rank, "other"), max(vals) if vals else np.nan, divided)
    return out


rows = []
for _, r in uni.iterrows():
    sl = street_lanes(r.intersection_id)
    major = {k: v for k, v in sl.items() if v[0] in ARTERIAL}
    vals = [v[1] for v in major.values() if not np.isnan(v[1])]
    rows.append({"intersection_id": r.intersection_id,
                 "n_major_streets": len(major),
                 "n_major_tagged": len(vals),
                 "lanes_max": max(vals) if vals else np.nan,
                 "lanes_any": int(bool(vals)),
                 "lanes_complete": int(len(major) > 0 and len(vals) == len(major)),
                 "any_divided": int(any(v[2] for v in major.values())),
                 "lane_detail": "|".join(f"{k}:{v[1]:g}{'d' if v[2] else ''}" if not np.isnan(v[1])
                                         else f"{k}:NA" for k, v in sorted(major.items()))})
L = pd.DataFrame(rows)
L["lane_band3"] = pd.cut(L["lanes_max"], [0, 3, 5, 99], labels=["1-3", "4-5", "6+"]).astype(str)
L.loc[L.lanes_max.isna(), "lane_band3"] = np.nan
L["lane_band2"] = pd.Series(np.where(L.lanes_max >= 6, "6+", "<=5"), index=L.index).where(L.lanes_max.notna())

# ramp distance
pts = gpd.GeoDataFrame(uni[["intersection_id"]], geometry=gpd.points_from_xy(uni.x, uni.y), crs=CRS)
near = gpd.sjoin_nearest(pts, term[["geometry"]], distance_col="ramp_dist_m")
near = near.groupby("intersection_id")["ramp_dist_m"].min()
L["ramp_dist_m"] = L["intersection_id"].map(near)
L["log_ramp_dist"] = np.log(L["ramp_dist_m"].clip(lower=25))
L["ramp_within_400"] = (L["ramp_dist_m"] <= 400).astype(int)
L.to_csv(os.path.join(WORK, "road_features.csv"), index=False)


# ================================================================ coverage report
t = pd.read_csv(os.path.join(WORK, "analysis_table.csv")).merge(L, on="intersection_id")
t["group"] = np.select([t.camera == 1, t.camera == 0], ["camera", "no camera"], "excluded")
main = t[t.camera.notna() & t.log_t06.notna()]


def cov(d, label):
    return {"group": label, "intersections": len(d), "cameras": int((d.camera == 1).sum()),
            "lanes_any": d.lanes_any.mean(), "lanes_complete": d.lanes_complete.mean(),
            "lanes_complete_cameras": d.loc[d.camera == 1, "lanes_complete"].mean(),
            "lanes_complete_no_camera": d.loc[d.camera == 0, "lanes_complete"].mean(),
            "median_lanes_max": d.lanes_max.median(),
            "share_6plus": (d.lanes_max >= 6).sum() / d.lanes_max.notna().sum(),
            "median_ramp_dist_m": d.ramp_dist_m.median(),
            "share_ramp_within_400": d.ramp_within_400.mean()}


rep = [cov(t, "universe (2,878)"), cov(main, "main sample (2,425)")]
for g in ("camera", "no camera"):
    rep.append(cov(main[main.group == g], f"main sample: {g}"))
for v in ("both_arterial", "strict_arterial"):
    for k in (1, 0):
        rep.append(cov(main[main[v] == k], f"main sample: {v}={k}"))
w = main.groupby("ward_2003").agg(n=("camera", "size"), cams=("camera", "sum"),
                                  lc=("lanes_complete", "mean"))
R = pd.DataFrame(rep)
R.to_csv(os.path.join(TABLES, "8_lane_coverage.csv"), index=False)
w.to_csv(os.path.join(TABLES, "8_lane_coverage_by_ward.csv"))

pd.set_option("display.width", 200)
print("\nLANE AND RAMP COVERAGE")
print(R.round(3).to_string(index=False))
print(f"\nlane completeness by ward (main sample, 50 wards): median {w.lc.median():.0%}, "
      f"range {w.lc.min():.0%}-{w.lc.max():.0%}; wards below 50%: {(w.lc < .5).sum()}")
print("lanes_max distribution (main sample):")
print(main.lanes_max.value_counts().sort_index().to_string())
print(f"divided major street at {main.any_divided.mean():.1%} of corners")
print("\nWrote data_work/road_features.csv, data_work/ramp_terminals.gpkg, "
      "tables/8_lane_coverage*.csv")
