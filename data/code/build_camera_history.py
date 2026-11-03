"""
build_camera_history.py  —  every Chicago intersection that EVER had a red
                            light camera, 2003 to 2018

WHY THIS FILE EXISTS
  The City of Chicago's portal file lists only cameras that are switched on
  today: 300 cameras at 149 intersections. But the programme peaked at 384
  cameras across 190 intersections in 2011. Every intersection that lost its
  camera is missing from the portal file, which means our data currently
  calls it "never had a camera". That is wrong, and it puts real camera
  sites into our comparison group.

  This script rebuilds the full history from CDOT's own annual reports.

HOW IT WORKS
  Each CDOT Automated Enforcement annual report lists, in an appendix, the
  intersections with an active camera that year. Line one year up against
  the next and every removal appears, including quiet ones the press never
  covered.

      2014 report appendix : 190 intersections  (the peak)
      2015 report appendix : 174 intersections
      2017 report appendix : ~151 intersections (PDF extraction, see below)
      2018 report appendix : 151 lines, 149 real intersections

  The 2018 appendix has two lines more than it has intersections because
  CDOT writes two corners twice under reversed names. We fix that by
  sorting each street pair before comparing, so "Foster and Northwest
  Highway" and "Northwest Highway and Foster" collapse into one.

  The 2017 roster came out of the PDF imperfectly (it misses a few
  multi-word names such as "Austin and Irving Park"). So we use it for one
  thing only: telling the March 2015 removals (gone by 2017) apart from the
  2017 removals (still issuing tickets in 2017, gone by 2018). It never
  decides whether a site is active.

SOURCES
  CDOT Automated Enforcement Reports, 2014 / 2015 / 2018
  Chicago Office of Inspector General, Red-Light Camera Program Review (2013)
      — the five relocation origins come from its Relocations table

TO RUN
      python3 build_camera_history.py              # writes camera_history.csv
      python3 build_camera_history.py other.csv    # writes somewhere else

  Needs y2014.txt, y2015.txt, y2017.txt and y2018.txt in the same folder:
  one intersection per line, exactly as the appendix prints it. Lines
  starting with # are notes and are skipped.

WHAT IT WRITES
  camera_history.csv  —  one row per intersection that ever had a camera:
  whether it is still active, which exact rosters list it, and when and in
  which wave it lost its camera.
"""

import csv
import os
import re
import sys

# seen_in is built from the three exact rosters; 2017 only dates removals
ROSTERS = [("2014", "y2014.txt"), ("2015", "y2015.txt"), ("2018", "y2018.txt")]
ROSTER_2017 = "y2017.txt"
OUTPUT = sys.argv[1] if len(sys.argv) > 1 else "camera_history.csv"

for path in [p for _, p in ROSTERS] + [ROSTER_2017]:
    if not os.path.exists(path):
        sys.exit(f"Cannot find {path}. Put the four roster files in this folder.")


# ---------------------------------------------------------------- cleaning

# CDOT spells the same place differently from year to year. These are the
# spellings we found that actually differ; without them a street looks like
# it vanished when it only changed its spelling.
FIXES = {
    "stoney island": "stony island",
    "van buran": "van buren",
    "4700 western": "47th and western",   # "4700 Western" means 47th & Western
    "kimball and lincoln and mccormick": "kimball and lincoln",
    "stony island/cornell": "stony island",   # one junction, two names
    "i-55": "i55",                            # the expressway, two spellings
    "lake shore dr.": "lake shore dr",        # stray full stop
}


def key(line):
    """Turn an appendix line into something comparable across years."""
    s = line.strip().lower()
    s = s.replace("*", "").strip()                 # removal markers
    s = re.sub(r"\s+", " ", s)
    s = s.rstrip(".")
    for wrong, right in FIXES.items():
        s = s.replace(wrong, right)
    parts = [p.strip() for p in s.split(" and ") if p.strip()]
    # Sorting the street names makes "A and B" equal "B and A".
    return " & ".join(sorted(parts))


def pretty(line):
    s = re.sub(r"\s+", " ", line.strip().replace("*", "").strip())
    return " & ".join(p.strip().title() for p in s.split(" and ") if p.strip())


# ---------------------------------------------------------------- read

seen = {}
for year, path in ROSTERS:
    with open(path, encoding="utf-8") as f:
        lines = [l for l in f if l.strip() and not l.startswith("#")]
    n_before = len(lines)
    for line in lines:
        k = key(line)
        rec = seen.setdefault(k, {"name": pretty(line), "years": []})
        if year not in rec["years"]:
            rec["years"].append(year)
    print(f"  {path}: {n_before} lines -> "
          f"{len(set(key(l) for l in lines))} distinct intersections")


with open(ROSTER_2017, encoding="utf-8") as f:
    in_2017 = {key(l) for l in f if l.strip() and not l.startswith("#")}
print(f"  {ROSTER_2017}: {len(in_2017)} distinct intersections (dates removals only)")


# ---------------------------------------------------------------- the five
# relocation origins, from the Inspector General's Relocations table. A
# relocated camera means that corner lost its camera, so these count as
# "ever had one" even though no annual appendix we have still lists them.

RELOCATED_AWAY = [
    "Kedzie & Fullerton",
    "State & Roosevelt",
    "Ontario & Kingsbury",
    "Western & Irving Park",
    "Ashland & Roosevelt",
]
for name in RELOCATED_AWAY:
    k = key(name.replace(" & ", " and "))
    if k not in seen:
        seen[k] = {"name": name, "years": ["pre-2014"]}


# ---------------------------------------------------------------- write

rows = []
for k, rec in sorted(seen.items()):
    years = rec["years"]
    active = "2018" in years
    if active:
        gone, wave = "", ""
    elif "2015" in years and k in in_2017:
        gone, wave = "2017", "2017 wave"                  # still ticketing in 2017
    elif "2015" in years:
        gone, wave = "2015-03-06", "March 2015 wave"      # gone before 2017
    elif "2014" in years:
        gone, wave = "2014-01-31", "January 2014 wave"    # in 2014, not 2015
    else:
        gone, wave = "before 2014", "relocated elsewhere" # relocation origins

    rows.append({
        "intersection": rec["name"],
        "match_key": k,
        "ever_had_camera": 1,
        "active_2018": int(active),
        "seen_in": " ".join(years),
        "removed_on": gone,
        "removal_wave": wave,
    })

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

active = sum(r["active_2018"] for r in rows)
print()
print(f"  EVER had a camera      : {len(rows)}")
print(f"  still active in 2018   : {active}")
print(f"  removed at some point  : {len(rows) - active}")
for w in ("January 2014 wave", "March 2015 wave", "2017 wave", "relocated elsewhere"):
    print(f"     {w:<22}: {sum(r['removal_wave'] == w for r in rows)}")
print()
print(f"  written to {OUTPUT}")
print()
print("  Check against CDOT's published counts:")
print("     2014 report says 190 intersections (384 cameras)")
print("     2015 report says 174, then 151 after the March 2015 wave")
print("     2018 report: 8 intersections removed in 2017")
print("     2018 report says 149 intersections (300 cameras)")
print("  If our numbers match theirs, the rebuild is sound.")
