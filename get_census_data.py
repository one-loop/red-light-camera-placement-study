"""
Download tract-level socioeconomic data for Cook County, IL (contains Chicago)
for the red-light-camera placement study.

Three vintages, matched to when cameras were placed:
  - 2000 Decennial Census (SF1 + SF3)  -> main analysis (most cameras went live 2003-2011)
  - ACS 2005-2009 5-year               -> robustness / cameras installed ~2008-2012
  - ACS 2020-2024 5-year               -> "current snapshot" robustness check

Also downloads the matching census-tract boundary shapefiles from Census TIGER.

Requirements:  pip install requests pandas geopandas
Optional:      a free Census API key (https://api.census.gov/data/key_signup.html)
               set it with:  export CENSUS_API_KEY=your_key   (Windows: set CENSUS_API_KEY=...)
               Without a key it still works (limit ~500 requests/day; this script uses 4).

Run:  python get_census_data.py
Output goes to ./census_out/
"""

import io
import os
import re
import zipfile

import numpy as np
import pandas as pd
import requests

OUT = "census_out"
STATE, COUNTY = "17", "031"          # Illinois, Cook County
KEY = os.environ.get("CENSUS_API_KEY")

# --------------------------------------------------------------------------
# 1. Exact Census variable codes
# --------------------------------------------------------------------------
# 2000 Census, Summary File 1 (100% count) -- race / ethnicity
SF1_2000 = {
    "P001001": "pop_total",
    "P008001": "race_total",         # P8: Hispanic or Latino by Race
    "P008003": "nh_white",           #   Not Hispanic: White alone
    "P008004": "nh_black",           #   Not Hispanic: Black alone
    "P008010": "hispanic",           #   Hispanic or Latino (any race)
}
# 2000 Census, Summary File 3 (sample, "long form") -- income, poverty, cars
SF3_2000 = {
    "P053001": "median_hh_income",   # P53: Median household income in 1999
    "P082001": "per_capita_income",  # P82: Per capita income in 1999
    "P087001": "pov_universe",       # P87: Poverty status in 1999 (universe)
    "P087002": "pov_below",          #   Income in 1999 below poverty level
    "H044001": "hh_total",           # H44: Tenure by vehicles available
    "H044003": "hh_owner_no_car",    #   Owner occupied: no vehicle
    "H044010": "hh_renter_no_car",   #   Renter occupied: no vehicle
}
# ACS 5-year detailed tables (same codes every year)
ACS = {
    "B01003_001E": "pop_total",
    "B03002_001E": "race_total",     # B03002: Hispanic or Latino origin by race
    "B03002_003E": "nh_white",
    "B03002_004E": "nh_black",
    "B03002_012E": "hispanic",
    "B19013_001E": "median_hh_income",
    "B19013_001M": "median_hh_income_moe",
    "B19301_001E": "per_capita_income",
    "B17001_001E": "pov_universe",   # B17001: Poverty status in past 12 months
    "B17001_002E": "pov_below",
    "B25044_001E": "hh_total",       # B25044: Tenure by vehicles available
    "B25044_003E": "hh_owner_no_car",
    "B25044_010E": "hh_renter_no_car",
}


def tract_code(name, raw):
    """Standard 6-digit tract code: 4-digit base + 2-digit suffix.

    'Census Tract 101'    -> '010100'
    'Census Tract 102.01' -> '010201'
    'Census Tract 8140'   -> '814000'
    The 2000 Census API returns the tract column in a shorter form (e.g. '0101'),
    so we read the code from the tract's name, which is written the same way in
    every census year. The raw column is only a fallback.
    """
    m = re.search(r"Census Tract (\d+)(?:\.(\d+))?", str(name))
    if m:
        return m.group(1).zfill(4) + (m.group(2) or "").ljust(2, "0")
    raw = str(raw).strip()
    if len(raw) == 4:          # base number only, no suffix
        return raw + "00"
    return raw.zfill(6)


def census_api(url, variables):
    params = {
        "get": "NAME," + ",".join(variables),
        "for": "tract:*",
        "in": f"state:{STATE} county:{COUNTY}",
    }
    if KEY:
        params["key"] = KEY
    r = requests.get(url, params=params, timeout=120)
    try:
        rows = r.json()
    except ValueError:
        print(f"\nCensus API did not return data for {url}")
        print(f"HTTP status: {r.status_code}")
        print("Server said:", r.text[:500].strip() or "(empty response)")
        if KEY:
            # Most common cause: the key is invalid (e.g. an IPUMS key instead of
            # a Census key) or not yet activated from the confirmation email.
            print("Retrying WITHOUT an API key...")
            params.pop("key")
            r = requests.get(url, params=params, timeout=120)
            rows = r.json()
        else:
            raise
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["GEOID"] = (df["state"].str.zfill(2) + df["county"].str.zfill(3)
                   + [tract_code(n, t) for n, t in zip(df["NAME"], df["tract"])])
    df = df.rename(columns=variables)
    for c in variables.values():
        df[c] = pd.to_numeric(df[c], errors="coerce")
        # Census uses large negative sentinels (e.g. -666666666) for "not available"
        df.loc[df[c] < -1000, c] = np.nan
    return df[["GEOID", "NAME"] + list(variables.values())]


def add_derived(df):
    """Turn raw counts into the shares used in the analysis."""
    df = df.copy()
    df["pct_black_nh"] = df["nh_black"] / df["race_total"]
    df["pct_hispanic"] = df["hispanic"] / df["race_total"]
    df["pct_white_nh"] = df["nh_white"] / df["race_total"]
    df["pct_nonwhite"] = 1 - df["pct_white_nh"]
    df["pct_poverty"] = df["pov_below"] / df["pov_universe"]
    df["pct_no_car"] = (df["hh_owner_no_car"] + df["hh_renter_no_car"]) / df["hh_total"]
    share_cols = ["pct_black_nh", "pct_hispanic", "pct_white_nh",
                  "pct_nonwhite", "pct_poverty", "pct_no_car"]
    df[share_cols] = df[share_cols].replace([np.inf, -np.inf], np.nan)
    return df


def sanity_check(df, label):
    w = df["pop_total"]
    print(f"\n--- {label}: {len(df)} tracts, total population {int(w.sum()):,}")
    print(f"    county share Black (NH): {df['nh_black'].sum() / df['race_total'].sum():.1%}")
    print(f"    county share Hispanic:   {df['hispanic'].sum() / df['race_total'].sum():.1%}")
    print(f"    county share in poverty: {df['pov_below'].sum() / df['pov_universe'].sum():.1%}")
    print(f"    households with no car:  "
          f"{(df['hh_owner_no_car'].sum() + df['hh_renter_no_car'].sum()) / df['hh_total'].sum():.1%}")
    print(f"    median of tract median HH income: ${df['median_hh_income'].median():,.0f}")
    bad = df[["pct_black_nh", "pct_hispanic", "pct_poverty", "pct_no_car"]].gt(1).any(axis=1).sum()
    if bad:
        print(f"    WARNING: {bad} tracts have a share > 100% -- check variable codes")


def get_2000():
    sf1 = census_api("https://api.census.gov/data/2000/dec/sf1", SF1_2000)
    sf3 = census_api("https://api.census.gov/data/2000/dec/sf3", SF3_2000)
    df = sf1.merge(sf3.drop(columns="NAME"), on="GEOID", how="outer")
    df = add_derived(df)
    # Known benchmark: Cook County 2000 census population = 5,376,741
    sanity_check(df, "Census 2000 (expect pop 5,376,741)")
    return df


def get_acs(year):
    df = census_api(f"https://api.census.gov/data/{year}/acs/acs5", ACS)
    df = add_derived(df)
    sanity_check(df, f"ACS {year - 4}-{year} 5-year")
    return df


# --------------------------------------------------------------------------
# 2. Tract boundaries (Census TIGER/Line)
# --------------------------------------------------------------------------
TIGER = {
    # 2000 tract boundaries -> use with Census 2000 AND ACS 2005-2009
    "tracts_2000": "https://www2.census.gov/geo/tiger/TIGER2010/TRACT/2000/tl_2010_17031_tract00.zip",
    # 2020 tract boundaries -> use with ACS 2020-2024
    "tracts_2020": "https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_17_tract.zip",
}


def get_boundaries(name, url):
    import geopandas as gpd
    r = requests.get(url, timeout=300)
    r.raise_for_status()
    folder = os.path.join(OUT, name)
    zipfile.ZipFile(io.BytesIO(r.content)).extractall(folder)
    shp = [f for f in os.listdir(folder) if f.endswith(".shp")][0]
    gdf = gpd.read_file(os.path.join(folder, shp))
    # Build the 11-digit tract ID from its parts (column names differ by vintage)
    parts = [("STATEFP00", "COUNTYFP00", "TRACTCE00"),
             ("STATEFP10", "COUNTYFP10", "TRACTCE10"),
             ("STATEFP", "COUNTYFP", "TRACTCE")]
    s, c, t = next(p for p in parts if all(x in gdf.columns for x in p))
    gdf["GEOID"] = (gdf[s].astype(str).str.zfill(2) + gdf[c].astype(str).str.zfill(3)
                    + gdf[t].astype(str).str.strip().str.zfill(6))
    gdf = gdf[gdf["GEOID"].str.startswith(STATE + COUNTY)]
    return gdf[["GEOID", "geometry"]]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)

    c2000 = get_2000()
    c2000.to_csv(f"{OUT}/tracts_census2000.csv", index=False)

    a2009 = get_acs(2009)
    a2009.to_csv(f"{OUT}/tracts_acs2005_2009.csv", index=False)

    # Census 2000 and ACS 2005-09 use the same (2000) tract map, so their IDs must agree
    same = c2000["GEOID"].isin(a2009["GEOID"]).sum()
    print(f"\nCensus 2000 tracts whose ID also appears in ACS 2005-09: {same} of {len(c2000)}")

    a2024 = get_acs(2024)
    a2024.to_csv(f"{OUT}/tracts_acs2020_2024.csv", index=False)

    try:
        g2000 = get_boundaries("tracts_2000", TIGER["tracts_2000"])
        g2020 = get_boundaries("tracts_2020", TIGER["tracts_2020"])
        # Ready-to-map files: boundaries with the data attached
        g2000.merge(c2000, on="GEOID", how="left").to_file(f"{OUT}/census2000_tracts.gpkg")
        g2000.merge(a2009, on="GEOID", how="left").to_file(f"{OUT}/acs2009_tracts.gpkg")
        g2020.merge(a2024, on="GEOID", how="left").to_file(f"{OUT}/acs2024_tracts.gpkg")
        for label, data, shapes in [("Census 2000", c2000, g2000),
                                    ("ACS 2005-09", a2009, g2000),
                                    ("ACS 2020-24", a2024, g2020)]:
            miss = data.loc[~data["GEOID"].isin(shapes["GEOID"]), "GEOID"]
            print(f"\n{label}: {len(miss)} of {len(data)} tracts without a matching shape")
            if len(miss):
                print("   e.g. data IDs: ", list(miss.head(5)))
                print("   e.g. shape IDs:", list(shapes["GEOID"].head(5)))
    except ImportError:
        print("\ngeopandas not installed -- skipped boundaries (pip install geopandas)")

    print(f"\nDone. Files are in ./{OUT}/")
