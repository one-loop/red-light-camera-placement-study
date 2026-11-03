"""
05_assemble.py  —  the final table: one row per intersection.

  camera = 1  had a camera by 2011 (195 sites, incl. 52 later removed)
  camera = 0  never had one
  camera = NaN  excluded from the main analysis: first camera in 2017-18
                (4 sites) or conflicting evidence (2 sites); see camera_site

WRITES
  data_work/analysis_table.csv   (+ .gpkg with points)
  tables/summary_by_group.csv
  figures/map_cameras.png, map_poverty.png, map_traffic.png
"""

import os

import geopandas as gpd
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import FIGURES, TABLES, WGS, WORK

matplotlib.use("Agg")

uni = gpd.read_file(os.path.join(WORK, "universe.gpkg"))
cams = gpd.read_file(os.path.join(WORK, "cameras.gpkg"))
traffic = pd.read_csv(os.path.join(WORK, "traffic.csv"))
census = pd.read_csv(os.path.join(WORK, "census.csv"))

# ---------------------------------------------------------------- cameras
cams = cams.dropna(subset=["intersection_id"]).copy()
cams["intersection_id"] = cams["intersection_id"].astype(int)
dups = cams["intersection_id"].duplicated(keep=False)
assert not dups.any(), cams.loc[dups, ["intersection", "intersection_id"]]
cam_cols = cams[["intersection_id", "intersection", "status", "removed", "removal_wave",
                 "go_live_year", "date_note"]].rename(
    columns={"intersection": "camera_site", "status": "camera_status"})

t = uni.drop(columns="geometry").merge(cam_cols, on="intersection_id", how="left")
t["camera"] = np.select([t.camera_status == "treated", t.camera_status.isna()],
                        [1.0, 0.0], np.nan)
t["removed"] = t["removed"].fillna(0).astype(int)

ll = uni.to_crs(WGS).geometry
t["lat"], t["lon"] = ll.y.round(6).to_numpy(), ll.x.round(6).to_numpy()

t = t.merge(traffic, on="intersection_id", how="left").merge(census, on="intersection_id", how="left")

keep_first = ["intersection_id", "street_1", "street_2", "streets", "lat", "lon",
              "class_1", "class_2", "n_legs", "both_arterial", "strict_arterial",
              "signal_from_camera", "camera", "camera_status", "camera_site",
              "removed", "removal_wave", "go_live_year", "date_note"]
t = t[keep_first + [c for c in t.columns if c not in keep_first
                    and c not in ("x", "y", "node", "n_names", "n_arterial", "n_strict",
                                  "osm_names", "sig_dist", "signalized", "in_city",
                                  "is_intersection", "arterial")]]
t.to_csv(os.path.join(WORK, "analysis_table.csv"), index=False)
gpd.GeoDataFrame(t, geometry=uni.geometry.values, crs=uni.crs).to_file(
    os.path.join(WORK, "analysis_table.gpkg"))


# ---------------------------------------------------------------- summary
print(f"ANALYSIS TABLE: {len(t):,} intersections")
print(t["camera"].value_counts(dropna=False).rename({1.0: "camera", 0.0: "no camera"}).to_string())
print(f"  of the cameras, later removed: {int(t.loc[t.camera == 1, 'removed'].sum())}")
analysable = t["camera"].notna() & t["log_t06"].notna()
print(f"  with a 2006 traffic count (main sample): {analysable.sum():,} "
      f"({int(t.loc[analysable, 'camera'].sum())} cameras)")
nc = t[(t.camera == 1) & t.log_t06.isna()]
print(f"  camera sites with NO 2006 count (dropped from main): {len(nc)}: "
      + ", ".join(nc.camera_site))

VARS = {"t06_main": "Traffic 2006, busier street (cars/day)",
        "both_arterial": "Both streets major",
        "pct_poverty_c00_q": "% in poverty",
        "median_income_c00_q": "Median household income ($1999)",
        "pct_black_c00_q": "% Black (non-Hispanic)",
        "pct_hispanic_c00_q": "% Hispanic",
        "pct_white_c00_q": "% White (non-Hispanic)",
        "pct_no_car_c00_q": "% households without a car"}
m = t[analysable]
rows = []
for c, lab in VARS.items():
    a, b = m.loc[m.camera == 1, c], m.loc[m.camera == 0, c]
    sd = np.sqrt((a.var() + b.var()) / 2)
    rows.append({"variable": lab, "camera_mean": a.mean(), "no_camera_mean": b.mean(),
                 "difference": a.mean() - b.mean(), "std_diff": (a.mean() - b.mean()) / sd})
summ = pd.DataFrame(rows)
summ.to_csv(os.path.join(TABLES, "summary_by_group.csv"), index=False)
print()
print("RAW COMPARISON (main sample, no traffic adjustment yet)")
with pd.option_context("display.float_format", "{:,.3f}".format, "display.width", 140):
    print(summ.to_string(index=False))


# ---------------------------------------------------------------- maps
ca = gpd.read_file(os.path.join(WORK, "community_areas.gpkg"))
g = gpd.GeoDataFrame(t, geometry=uni.geometry.values, crs=uni.crs)
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "text.color": INK,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})


def base(title):
    fig, ax = plt.subplots(figsize=(6.5, 8.5))
    ca.boundary.plot(ax=ax, color="#d6d5d0", linewidth=0.5)
    ax.set_axis_off()
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    return fig, ax


fig, ax = base("Signalized major-street intersections and red-light cameras")
g[g.camera == 0].plot(ax=ax, markersize=3, color="#b5b4ae", label=f"No camera ({int((g.camera == 0).sum()):,})")
g[(g.camera == 1) & (g.removed == 0)].plot(ax=ax, markersize=14, color="#2a78d6",
                                           edgecolor=SURFACE, linewidth=0.5,
                                           label=f"Camera by 2011, still active ({int(((g.camera == 1) & (g.removed == 0)).sum())})")
g[(g.camera == 1) & (g.removed == 1)].plot(ax=ax, markersize=14, color="#eb6834",
                                           edgecolor=SURFACE, linewidth=0.5,
                                           label=f"Camera by 2011, later removed ({int(((g.camera == 1) & (g.removed == 1)).sum())})")
g[g.camera.isna()].plot(ax=ax, markersize=14, facecolor="none", edgecolor=INK, linewidth=0.8,
                        label=f"Excluded: 2017-18 or unclear ({int(g.camera.isna().sum())})")
ax.legend(loc="lower left", frameon=False)
fig.savefig(os.path.join(FIGURES, "map_cameras.png"), dpi=200, bbox_inches="tight")

for col, title, fname, fmt in [
        ("pct_poverty_c00_q", "% in poverty within 1/4 mile (Census 2000)", "map_poverty.png", "{:.0%}"),
        ("log_t06", "Traffic, busier street, 2006 (log cars/day)", "map_traffic.png", None)]:
    fig, ax = base(title)
    s = g.dropna(subset=[col]).sort_values(col)
    sc = ax.scatter(s.geometry.x, s.geometry.y, c=s[col], s=5,
                    cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
                        "blue", ["#cde2fb", "#6da7ec", "#256abf", "#0d366b"]))
    cb = fig.colorbar(sc, ax=ax, shrink=0.4, location="right")
    cb.outline.set_visible(False)
    if col == "log_t06":
        ticks = np.log([5000, 10000, 20000, 40000, 80000])
        cb.set_ticks(ticks, labels=["5k", "10k", "20k", "40k", "80k"])
    else:
        cb.ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    cam = g[g.camera == 1]
    ax.scatter(cam.geometry.x, cam.geometry.y, s=16, facecolor="none", edgecolor="#eb6834",
               linewidth=0.8, label="Camera by 2011")
    ax.legend(loc="lower left", frameon=False)
    fig.savefig(os.path.join(FIGURES, fname), dpi=200, bbox_inches="tight")
print("\nmaps written to figures/")
