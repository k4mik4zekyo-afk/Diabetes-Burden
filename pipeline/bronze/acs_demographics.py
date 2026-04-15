"""
Bronze ingest: U.S. Census ACS 5-Year Estimates (race, poverty, insurance).

Two API calls are made against the ACS 5-year detailed + profile tables:
  1. Detailed table B03002 (race/ethnicity) + B17001 (poverty)
  2. Data Profile DP03 (health insurance) — uninsured count and percentage

Both calls are for California (state FIPS 06), all counties.
Results are merged on county FIPS and stored as a single bronze table.

Variables ingested:
  B03002_001E  Total population
  B03002_003E  Non-Hispanic White alone
  B03002_004E  Non-Hispanic Black alone
  B03002_006E  Non-Hispanic Asian alone
  B03002_012E  Hispanic or Latino (any race)
  B17001_001E  Total for poverty determination
  B17001_002E  Below poverty line
  DP03_0096E   Civilian noninstitutionalized population (insurance denominator)
  DP03_0099E   Without health insurance coverage (count)
  DP03_0099PE  Without health insurance coverage (percent)

Source: Census Bureau ACS 5-Year, 2022 vintage.
API docs: https://api.census.gov/data/2022/acs/acs5/variables.html
"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import requests

import config

# Variables fetched from the detailed ACS table
DETAIL_VARS = [
    "NAME",
    "B03002_001E",  # Total population
    "B03002_003E",  # Non-Hispanic White
    "B03002_004E",  # Non-Hispanic Black
    "B03002_006E",  # Non-Hispanic Asian
    "B03002_012E",  # Hispanic or Latino
    "B17001_001E",  # Poverty determination population
    "B17001_002E",  # Below poverty line
]

# Variables fetched from the ACS Data Profile (DP03)
PROFILE_VARS = [
    "NAME",
    "DP03_0096E",   # Civilian noninstitutionalized population
    "DP03_0099E",   # Without health insurance — count
    "DP03_0099PE",  # Without health insurance — percent
]


def _fetch_census(base_url: str, variables: list[str], api_key: str) -> pd.DataFrame:
    """Generic helper: fetch ACS variables for all CA counties."""
    params = {
        "get": ",".join(variables),
        "for": "county:*",
        "in":  "state:06",
        "key": api_key,
    }
    response = requests.get(base_url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    headers, *rows = data
    return pd.DataFrame(rows, columns=headers)


def ingest_acs(
    api_key: str = config.CENSUS_API_KEY,
    acs_year: int = config.ACS_YEAR,
) -> pd.DataFrame:
    """
    Fetch ACS race, poverty, and insurance data for all CA counties.

    Returns a merged DataFrame with one row per county.
    Raises ValueError if no Census API key is configured.
    """
    if not api_key:
        raise ValueError(
            "CENSUS_API_KEY is not set. Add it to your .env file. "
            "Get a free key at https://api.census.gov/data/key_signup.html"
        )

    base_detail  = f"https://api.census.gov/data/{acs_year}/acs/acs5"
    base_profile = f"https://api.census.gov/data/{acs_year}/acs/acs5/profile"

    print(f"[bronze/acs] Fetching detailed table (B03002, B17001) for {acs_year} ...")
    df_detail = _fetch_census(base_detail, DETAIL_VARS, api_key)

    print(f"[bronze/acs] Fetching data profile (DP03) for {acs_year} ...")
    df_profile = _fetch_census(base_profile, PROFILE_VARS, api_key)

    # Merge on state + county FIPS components
    df = df_detail.merge(
        df_profile[["state", "county"] + [v for v in PROFILE_VARS if v != "NAME"]],
        on=["state", "county"],
        how="left",
    )

    df["county_fips"] = df["state"] + df["county"]
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()

    print(f"[bronze/acs] Done — {len(df):,} counties")
    return df
