"""
locate_cameras.py  —  put every camera intersection on the map

WHY THIS FILE EXISTS
  camera_history.csv lists 201 intersections that ever had a red light
  camera, but only as street names: "Western and Pratt". Everything else in
  our project uses latitude and longitude. Names cannot be joined to
  coordinates, so this script turns each name into a point.

HOW IT WORKS
  Our crash file records the street name and the exact spot of every crash.
  So to find the corner of Western and Pratt, we take every crash on
  Western, every crash on Pratt, and find the two that happened closest
  together. That spot is the corner.

HOW WE KNOW IT WORKS
  149 of the 201 intersections still have cameras today, and the city's
  portal file gives their real coordinates. So we locate those 149 the hard
  way and compare against the real answer. If our guesses land on top of
  the city's, the method is sound and we can trust the 52 we had to
  reconstruct.

TO RUN
      pip install pandas
      python3 locate_cameras.py

  Needs camera_history.csv, the crash CSV and the camera CSV in this folder.

WHAT IT WRITES
  camera_history_located.csv  —  201 rows with latitude and longitude.
"""

import math
import os
import sys
import pandas as pd

# ---------------------------------------------------------------- FILES

HISTORY = "camera_history.csv"
CRASHES = "Traffic_Crashes_-_Crashes_20260920.csv"
CAMERAS = "Red_Light_Camera_Locations_20260920.csv"
OUTPUT = "camera_history_located.csv"

for path in (HISTORY, CRASHES, CAMERAS):
    if not os.path.exists(path):
        sys.exit(f"Cannot find {path}\n"
                 f"Put this script in the same folder as the CSVs, or change "
                 f"the filename at the top of this file.")

PER_LAT = 111320.0
PER_LON = 111320.0 * math.cos(math.radians(41.88))


def metres(a, b):
    return math.hypot((a[0] - b[0]) * PER_LAT, (a[1] - b[1]) * PER_LON)


# ---------------------------------------------------------------- crashes

print("Reading the crash file. A minute or two on the full file.")

c = pd.read_csv(CRASHES,
                usecols=lambda x: x.strip().upper() in
                ("STREET_NAME", "LATITUDE", "LONGITUDE"),
                low_memory=False)
c.columns = [x.strip().upper() for x in c.columns]
c = c.dropna(subset=["LATITUDE", "LONGITUDE", "STREET_NAME"])

# Street names arrive with the type attached: "WESTERN AVE", "PRATT BLVD".
# We strip it so "WESTERN" matches "WESTERN AVE".
SUFFIX = (" AVENUE", " AVE", " STREET", " ST", " ROAD", " RD", " BOULEVARD",
          " BLVD", " DRIVE", " DR", " PARKWAY", " PKWY", " HIGHWAY", " HWY",
          " PLACE", " PL", " COURT", " CT", " TERRACE", " TER", " SQUARE",
          " SQ", " WAY", " EXPRESSWAY", " EXPY", " LANE", " LN", " CIRCLE",
          " CIR")

# CDOT and the police spell some streets differently, and CDOT has one typo.
SPELLING = {
    "VAN BURAN": "VAN BUREN",          # CDOT's own misspelling
    "STONEY ISLAND": "STONY ISLAND",
    "UPPER WACKER": "WACKER",
    "LOWER WACKER": "WACKER",
    "NORTHWEST HIGHWAY": "NORTHWEST HWY",
}


def base(name):
    n = str(name).strip().upper()
    n = n.replace(".", "").replace("-", " ")
    for s in SUFFIX:
        if n.endswith(s):
            n = n[: -len(s)]
            break
    n = " ".join(n.split())
    return SPELLING.get(n, n)


def variants(name):
    """CDOT writes some corners as 'Archer/Narragansett', meaning either
    street. Return every spelling worth trying, best first."""
    raw = str(name).strip()
    out = []
    for part in ([raw] if "/" not in raw else raw.split("/") + [raw]):
        b = base(part)
        if b and b not in out:
            out.append(b)
    return out


c["BASE"] = c["STREET_NAME"].map(base)
by_street = {k: list(zip(v["LATITUDE"], v["LONGITUDE"]))
             for k, v in c.groupby("BASE")}
print(f"  {len(c):,} crashes with a location, on {len(by_street):,} streets\n")


# ---------------------------------------------------------------- locate

STEP = 0.003                       # grid bucket, roughly 300 m


def points_on(street):
    """All crashes on this street. Falls back to a loose name match, because
    the police write 'DR MARTIN LUTHER KING JR' where CDOT writes 'Martin
    Luther King Drive'."""
    if street in by_street:
        return by_street[street]
    # Match on whole words only, so NORTH never picks up NORTHWEST HWY.
    want = set(street.split())
    loose = []
    for known, pts in by_street.items():
        have = set(known.split())
        if want <= have or have <= want:
            loose += pts
    return loose


def corner(a, b):
    """Where do street a and street b meet? Returns (lat, lon, gap)."""
    pa, pb = points_on(a), points_on(b)
    if not pa or not pb:
        return None

    grid = {}
    for p in pb:
        grid.setdefault((round(p[0] / STEP), round(p[1] / STEP)), []).append(p)

    # Start tight, widen only if nothing turns up.
    for reach in (1, 3, 8):
        best = None
        for p in pa:
            gx, gy = round(p[0] / STEP), round(p[1] / STEP)
            for dx in range(-reach, reach + 1):
                for dy in range(-reach, reach + 1):
                    for q in grid.get((gx + dx, gy + dy), ()):
                        d = metres(p, q)
                        if best is None or d < best[2]:
                            best = (p, q, d)
        if best is not None:
            p, q, d = best
            return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, d)
    return None


hist = pd.read_csv(HISTORY)
rows = []
for r in hist.itertuples():
    halves = str(r.intersection).split("&")
    found = None
    if len(halves) == 2:
        # try every spelling of each half, keep the closest pair of crashes
        for va in variants(halves[0]):
            for vb in variants(halves[1]):
                hit = corner(va, vb)
                if hit and (found is None or hit[2] < found[2]):
                    found = hit
    d = r._asdict()
    d.pop("Index", None)
    if found:
        lat, lon, gap = found
        d.update(latitude=round(lat, 6), longitude=round(lon, 6),
                 gap_m=round(gap))
    else:
        d.update(latitude="", longitude="", gap_m="")
    rows.append(d)

out = pd.DataFrame(rows)
located = out["latitude"] != ""
print(f"  located {located.sum()} of {len(out)} intersections\n")


# ---------------------------------------------------------------- check

# The real test: for the 149 that still have cameras, how close did we get
# to the city's own published coordinates?

cam = pd.read_csv(CAMERAS)
cam.columns = [x.upper() for x in cam.columns]
cam_pts = list(zip(cam["LATITUDE"].astype(float),
                   cam["LONGITUDE"].astype(float)))

errors = []
for r in out[located & (out["active_2018"] == 1)].itertuples():
    p = (float(r.latitude), float(r.longitude))
    errors.append(min(metres(p, q) for q in cam_pts))

print("HOW ACCURATE IS THIS? (checked against the city's own coordinates)")
if errors:
    errors.sort()
    for lim in (25, 50, 100, 200):
        n = sum(1 for e in errors if e <= lim)
        print(f"   within {lim:>3} m of a real camera: "
              f"{n:>3} of {len(errors)}   ({100*n/len(errors):.0f}%)")
    print(f"   median error: {errors[len(errors)//2]:.0f} m")
    print()
    print("   These 149 still have cameras, so the city publishes where they")
    print("   are. We found them from crash records alone and compared. The")
    print("   same method produced the 52 we had to reconstruct, so this is")
    print("   how much to trust those.")

out.to_csv(OUTPUT, index=False)
print()
print(f"  written to {OUTPUT}")
print(f"     ever had a camera : {len(out)}")
print(f"     still active      : {int(out['active_2018'].sum())}")
print(f"     removed           : {int((out['active_2018'] == 0).sum())}")