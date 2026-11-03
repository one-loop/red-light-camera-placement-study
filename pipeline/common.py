"""
common.py  —  shared paths, map projection and street-name cleaning.

Every pipeline step imports from here so that "Western Ave", "N WESTERN AVE"
and "North Western Avenue" are cleaned the same way everywhere.
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")            # teammates' files
RAW = os.path.join(ROOT, "data_raw")         # our downloads (OSM, boundaries)
WORK = os.path.join(ROOT, "data_work")       # intermediate outputs
TABLES = os.path.join(ROOT, "tables")
FIGURES = os.path.join(ROOT, "figures")
CENSUS = os.path.join(ROOT, "census_out")

for d in (RAW, WORK, TABLES, FIGURES):
    os.makedirs(d, exist_ok=True)

# UTM zone 16N, metres. All distances in the project are measured in this.
CRS = 26916
WGS = 4326

QUARTER_MILE = 402.3
HALF_MILE = 804.7

CAMERA_YEARS = (2003, 2011)        # "treated" = first camera in this window
# OSM's "tertiary" includes real Chicago arterials (Addison, Austin, Garfield
# Blvd all carry cameras), so it counts as major. STRICT is for a robustness
# check that keeps only the top classes.
ARTERIAL = {"trunk", "primary", "secondary", "tertiary"}
STRICT_ARTERIAL = {"trunk", "primary", "secondary"}

# An unnamed expressway ramp is labelled "ramp"; a camera named after an
# expressway ("Cicero & I-55") may match it.
EXPRESSWAYS = {"stevenson", "kennedy", "eisenhower", "dan ryan", "edens",
               "bishop ford", "skyway", "lake shore"}


# ---------------------------------------------------------------- names

# Street types and directions are dropped so that every source agrees.
TYPES = {
    "avenue", "ave", "av", "street", "st", "road", "rd", "boulevard", "blvd",
    "drive", "dr", "parkway", "pkwy", "highway", "hwy", "way", "lane", "ln",
    "expressway", "expy", "square", "sq", "circle", "cir", "plaza",
}
# ...except these: in Chicago "47th Place" is a different (small) street
# from "47th Street", one block away. They are kept, in short form.
KEEP_TYPES = {"place": "pl", "pl": "pl", "court": "ct", "ct": "ct",
              "terrace": "ter", "ter": "ter"}
DIRECTIONS = {"n", "s", "e", "w", "north", "south", "east", "west"}

# One name per street. Left side: what a source may write after cleaning.
# Right side: the name we use. Covers renamings since 2006 (Congress,
# Lake Shore Drive), honorary names, and spellings in the CDOT reports.
ALIASES = {
    "ida b wells": "congress",
    "jean baptiste point dusable lake shore": "lake shore",
    "dusable lake shore": "lake shore",
    "martin luther king jr": "king",
    "dr martin luther king jr": "king",
    "doctor martin luther king junior": "king",
    "martin luther king": "king",
    "mlk": "king",
    "stoney island": "stony island",
    "van buran": "van buren",
    "i55": "stevenson",
    "i 55": "stevenson",
    "adlai e stevenson": "stevenson",
    "stevenson": "stevenson",
    "northwest": "northwest",
    "cermak": "cermak",
    "22nd": "cermak",
    "lasalle": "la salle",
    "la salle": "la salle",
    "desplaines": "des plaines",
    "de koven": "dekoven",
    "mccormick": "mc cormick",
    "o brien": "obrien",
}


def clean_name(name):
    """'N Western Avenue' -> 'western'; '103Rd Street' -> '103rd'."""
    if name is None:
        return ""
    s = str(name).lower().strip()
    if s in ("", "nan", "none"):
        return ""
    s = s.replace("-", " ").replace("/", " ")
    s = re.sub(r"[.,'’]", "", s)
    words = s.split()
    # "upper wacker", "lower wacker" are one street for our purposes
    words = [w for w in words if w not in ("upper", "lower")]
    # a leading direction is dropped unless it IS the name ("North Avenue")
    if len(words) > 1 and words[0] in DIRECTIONS and words[1] not in TYPES:
        words = words[1:]
    while len(words) > 1 and words[-1] in TYPES:
        words = words[:-1]
    if len(words) > 1 and words[-1] in KEEP_TYPES:
        words[-1] = KEEP_TYPES[words[-1]]
    # trailing direction after the type, e.g. "lake shore dr n"
    if len(words) > 1 and words[-1] in DIRECTIONS:
        words = words[:-1]
        while len(words) > 1 and words[-1] in TYPES:
            words = words[:-1]
    s = " ".join(words)
    return ALIASES.get(s, s)


def split_camera_name(name):
    """CDOT writes 'Archer/Narragansett & 55Th'. Return the set of cleaned
    street names on each side: [{'archer','narragansett'}, {'55th'}]."""
    sides = []
    for half in str(name).split("&"):
        opts = {clean_name(p) for p in half.split("/")}
        opts.discard("")
        if opts:
            sides.append(opts)
    return sides
