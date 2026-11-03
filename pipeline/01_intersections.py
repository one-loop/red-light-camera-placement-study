"""
01_intersections.py  —  the universe: every signalized intersection on a
                        major Chicago street, with or without a camera.

HOW
  1. City outline = the 77 community areas merged together.
  2. OpenStreetMap drivable streets for that outline (osmnx), in metres.
  3. One real intersection is often several OSM nodes (medians, double
     lanes). consolidate_intersections merges nodes within TOL metres.
  4. Each merged node gets the names and road classes of the streets that
     touch it.
  5. Signalized = an OSM traffic_signals point within 30 m.
  6. Keep: >= 2 different street names, >= 1 of them trunk/primary/secondary.

WRITES
  data_work/intersections_all.gpkg   every merged node with its flags
  data_work/intersections.gpkg       the universe (signalized, arterial)

RUN
  python pipeline/01_intersections.py [tolerance_m]      default 15
"""

import os
import sys

import geopandas as gpd
import osmnx as ox
import pandas as pd

from common import ARTERIAL, CRS, RAW, STRICT_ARTERIAL, WGS, WORK, clean_name

TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
SIGNAL_RADIUS = 30

ox.settings.use_cache = True
ox.settings.cache_folder = os.path.join(RAW, "osmnx_cache")
ox.settings.log_console = False


# ---------------------------------------------------------------- outline

ca = gpd.read_file(os.path.join(RAW, "igwz-8jzy.geojson")).to_crs(CRS)
ca["community_area"] = ca["area_numbe"].astype(int)
ca[["community_area", "community", "geometry"]].to_file(
    os.path.join(WORK, "community_areas.gpkg"))
city = ca.dissolve().geometry.iloc[0]
gpd.GeoSeries([city], crs=CRS).to_file(os.path.join(WORK, "city.gpkg"))
# download a little beyond the edge so border intersections are complete
city_dl = gpd.GeoSeries([city.buffer(300)], crs=CRS).to_crs(WGS).iloc[0]


# ---------------------------------------------------------------- OSM

graph_file = os.path.join(RAW, "chicago_drive.graphml")
if os.path.exists(graph_file):
    G = ox.load_graphml(graph_file)
else:
    print("Downloading the Chicago street network (a few minutes)...")
    G = ox.graph_from_polygon(city_dl, network_type="drive")
    ox.save_graphml(G, graph_file)
print(f"  OSM drive graph: {len(G):,} nodes, {G.number_of_edges():,} edges")

sig_file = os.path.join(RAW, "signals.gpkg")
if os.path.exists(sig_file):
    sig = gpd.read_file(sig_file)
else:
    print("Downloading OSM traffic signals...")
    # the public Overpass servers are often busy: back off, then try a mirror
    import time
    ox.settings.overpass_rate_limit = False     # don't wait on /status
    for attempt, url in enumerate(["https://maps.mail.ru/osm/tools/overpass/api",
                                   "https://overpass-api.de/api",
                                   "https://overpass.private.coffee/api",
                                   "https://overpass.kumi.systems/api"]):
        ox.settings.overpass_url = url
        try:
            sig = ox.features_from_polygon(city_dl, {"highway": "traffic_signals"})
            break
        except Exception as err:
            print(f"  {url} failed ({type(err).__name__}); retrying")
            time.sleep(20 * (attempt + 1))
    else:
        sys.exit("Could not reach any Overpass server. Try again later.")
    sig = sig[sig.geometry.geom_type == "Point"].reset_index()[["id", "geometry"]]
    sig.to_file(sig_file)
sig = sig.to_crs(CRS)
print(f"  OSM traffic_signals points: {len(sig):,}")


# ---------------------------------------------------------------- merge

Gp = ox.project_graph(G, to_crs=f"EPSG:{CRS}")
Gc = ox.consolidate_intersections(Gp, tolerance=TOL, rebuild_graph=True,
                                  dead_ends=False, reconnect_edges=True)
print(f"  after merging nodes within {TOL:g} m: {len(Gc):,} nodes")

RANK = {"motorway": 0, "trunk": 1, "primary": 2, "secondary": 3,
        "tertiary": 4, "unclassified": 5, "residential": 6}


def as_list(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []
    return list(x) if isinstance(x, (list, tuple, set)) else [x]


rows = []
for n, data in Gc.nodes(data=True):
    best = {}                                      # name -> best class rank
    raw_names = set()
    for u, v, e in list(Gc.in_edges(n, data=True)) + list(Gc.out_edges(n, data=True)):
        hws = as_list(e.get("highway"))
        is_link = all(str(h).endswith("_link") for h in hws)
        names = as_list(e.get("name"))
        # expressway ramps rarely carry a name; use the route number instead
        if not names and any(str(h).startswith("motorway") for h in hws):
            names = as_list(e.get("ref"))[:1] or ["ramp"]
        if is_link and not any(str(h).startswith("motorway") for h in hws):
            continue
        for nm in names:
            c = clean_name(nm)
            if not c:
                continue
            raw_names.add(str(nm))
            r = min(RANK.get(str(h).replace("_link", ""), 9) for h in hws)
            best[c] = min(best.get(c, 9), r)
    ordered = sorted(best, key=lambda k: (best[k], k))
    inv = {v: k for k, v in RANK.items()}
    classes = [inv.get(best[k], "other") for k in ordered]
    rows.append({
        "node": n,
        "x": data["x"], "y": data["y"],
        "n_legs": data.get("street_count", None),
        "n_names": len(ordered),
        "streets": "|".join(ordered),
        "street_1": ordered[0] if ordered else "",
        "street_2": ordered[1] if len(ordered) > 1 else "",
        "class_1": classes[0] if classes else "",
        "class_2": classes[1] if len(classes) > 1 else "",
        "n_arterial": sum(c in ARTERIAL for c in classes),
        "n_strict": sum(c in STRICT_ARTERIAL for c in classes),
        "osm_names": "|".join(sorted(raw_names)),
    })

nodes = gpd.GeoDataFrame(rows, geometry=gpd.points_from_xy(
    [r["x"] for r in rows], [r["y"] for r in rows]), crs=CRS)

# signalized?
near = gpd.sjoin_nearest(nodes[["node", "geometry"]], sig[["geometry"]],
                         max_distance=SIGNAL_RADIUS, distance_col="sig_dist")
near = near.groupby("node")["sig_dist"].min()
nodes["sig_dist"] = nodes["node"].map(near)
nodes["signalized"] = nodes["sig_dist"].notna()
nodes["in_city"] = nodes.within(city)
nodes["is_intersection"] = nodes["n_names"] >= 2
nodes["arterial"] = nodes["n_arterial"] >= 1
nodes["both_arterial"] = (nodes["n_arterial"] >= 2).astype(int)
nodes["strict_arterial"] = (nodes["n_strict"] >= 1).astype(int)

nodes.to_file(os.path.join(WORK, "intersections_all.gpkg"))

uni = nodes[nodes.signalized & nodes.in_city & nodes.is_intersection
            & nodes.arterial].copy()
uni = uni.reset_index(drop=True)
uni["intersection_id"] = uni.index + 1
uni.to_file(os.path.join(WORK, "intersections.gpkg"))


# ---------------------------------------------------------------- report

inside = nodes[nodes.in_city]
print()
print("UNIVERSE")
print(f"  merged nodes in the city              : {len(inside):,}")
print(f"  ... signalized                        : {inside.signalized.sum():,}"
      "   (city says ~3,000 signalized intersections)")
print(f"  ... and >= 2 street names             : "
      f"{(inside.signalized & inside.is_intersection).sum():,}")
print(f"  ... and on a major street (UNIVERSE)  : {len(uni):,}")
print(f"  of which both streets major           : {uni.both_arterial.sum():,}")
print(f"  with a trunk/primary/secondary street : {uni.strict_arterial.sum():,}")
orphan = gpd.sjoin_nearest(sig[["geometry"]], nodes[["geometry"]],
                           max_distance=SIGNAL_RADIUS, how="left")
print(f"  signal points with no node within {SIGNAL_RADIUS} m : "
      f"{orphan['index_right'].isna().sum():,} of {len(sig):,}")
print(uni["class_1"].value_counts().to_string())
