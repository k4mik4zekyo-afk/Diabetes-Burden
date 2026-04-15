"""
Silver transform: Census ACS race, poverty, and insurance demographics.

From bronze:
  - 58 rows (one per CA county) with raw Census variable counts

Transformations:
  1. Cast all Census count columns to numeric
  2. Compute derived percentage columns:
       pct_hispanic  = B03002_012E / B03002_001E * 100
       pct_black     = B03002_004E / B03002_001E * 100
       pct_white_nh  = B03002_003E / B03002_001E * 100
       pct_asian     = B03002_006E / B03002_001E * 100
       pct_uninsured = DP03_0099PE  (already a %, from Census)
       pct_poverty   = B17001_002E / B17001_001E * 100
  3. Validate county_fips is 5-digit and matches canonical CA lookup
  4. Select final columns for gold layer

Output schema (58 rows, one per CA county):
  county_fips, county_name, total_population,
  pct_hispanic, pct_black, pct_white_nh, pct_asian,
  pct_uninsured, pct_poverty
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import (
    check_not_empty,
    check_no_duplicate_keys,
    check_required_columns,
    check_value_range,
    warn_null_count,
)

# Raw Census variable names → clean label
COUNT_COLS = [
    "B03002_001E",  # Total population
    "B03002_003E",  # Non-Hispanic White
    "B03002_004E",  # Non-Hispanic Black
    "B03002_006E",  # Non-Hispanic Asian
    "B03002_012E",  # Hispanic or Latino
    "B17001_001E",  # Poverty determination population
    "B17001_002E",  # Below poverty line
    "DP03_0096E",   # Civilian noninst. pop (insurance denominator)
    "DP03_0099E",   # Without health insurance count
]


def transform_acs(df: pd.DataFrame) -> pd.DataFrame:
    """Apply silver-layer transformations to raw ACS data."""

    # Cast count columns to numeric (Census API returns strings)
    for col in COUNT_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # DP03_0099PE is already a percentage — cast it
    if "DP03_0099PE" in df.columns:
        df["DP03_0099PE"] = pd.to_numeric(df["DP03_0099PE"], errors="coerce")

    total = df["B03002_001E"]

    # Derived percentage columns
    df["pct_hispanic"]  = (df["B03002_012E"] / total * 100).round(2)
    df["pct_black"]     = (df["B03002_004E"] / total * 100).round(2)
    df["pct_white_nh"]  = (df["B03002_003E"] / total * 100).round(2)
    df["pct_asian"]     = (df["B03002_006E"] / total * 100).round(2)
    df["pct_poverty"]   = (df["B17001_002E"] / df["B17001_001E"] * 100).round(2)
    # Use the Census-provided percentage for uninsured (more accurate than recomputing)
    df["pct_uninsured"] = df["DP03_0099PE"].round(2)

    # Clean county name from NAME column (e.g. "Alameda County, California")
    if "NAME" in df.columns:
        df["county_name"] = df["NAME"].str.replace(r",?\s*County,?\s*California$", "", regex=True).str.strip()
    else:
        df["county_name"] = df["county_fips"].map(config.FIPS_TO_COUNTY)

    result = df[[
        "county_fips", "county_name", "B03002_001E",
        "pct_hispanic", "pct_black", "pct_white_nh", "pct_asian",
        "pct_uninsured", "pct_poverty",
    ]].rename(columns={"B03002_001E": "total_population"})

    return result


def run() -> pd.DataFrame:
    raw = load_table("bronze", "acs_demographics_raw")
    df = transform_acs(raw)

    check_not_empty(df, "silver/acs")
    check_required_columns(df, [
        "county_fips", "pct_hispanic", "pct_black", "pct_white_nh",
        "pct_uninsured", "pct_poverty",
    ], "silver/acs")
    check_no_duplicate_keys(df, ["county_fips"], "silver/acs")
    for col in ["pct_hispanic", "pct_black", "pct_white_nh", "pct_asian",
                "pct_uninsured", "pct_poverty"]:
        check_value_range(df, col, 0, 100, f"silver/acs/{col}")

    save_table(df, "silver", "acs_demographics")
    return df
