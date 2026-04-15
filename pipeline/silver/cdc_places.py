"""
Silver transform: CDC PLACES county diabetes prevalence.

From bronze:
  - 4,640 rows covering all measures and both prevalence types for CA counties

Transformations:
  1. Filter to measureid = 'DIABETES' only
  2. Filter to data_value_type = 'Age-adjusted prevalence' only
     (CDC PLACES uses "Age-adjusted prevalence", not "Age-adjusted" — verified in Phase 1)
  3. Strip " County, California" suffix from locationname to get clean county name
  4. Add county_fips from canonical CA_COUNTY_FIPS lookup in config
  5. Cast data_value to float, rename to diabetes_prev_age_adj
  6. Select and rename columns to standard schema

Output schema (one row per county, 58 rows expected):
  county_fips, county_name, diabetes_prev_age_adj, totalpopulation, year
"""

from __future__ import annotations

import re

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


_COUNTY_SUFFIX_RE = re.compile(r",?\s*County,?\s*California$", re.IGNORECASE)


def _clean_county_name(raw: str) -> str:
    """Strip ' County, California' suffix → 'Alameda'."""
    return _COUNTY_SUFFIX_RE.sub("", raw).strip()


def transform_cdc_places(df: pd.DataFrame) -> pd.DataFrame:
    """Apply silver-layer transformations to raw CDC PLACES data."""

    # Filter to diabetes age-adjusted prevalence
    df = df[df["measureid"] == "DIABETES"].copy()
    df = df[df["data_value_type"] == "Age-adjusted prevalence"].copy()

    # Clean county name and look up FIPS
    df["county_name"] = df["locationname"].apply(_clean_county_name)
    df["county_fips"] = df["county_name"].map(config.CA_COUNTY_FIPS)

    # Log counties that couldn't be matched to a FIPS code
    unmatched = df[df["county_fips"].isna()]["county_name"].unique()
    if len(unmatched) > 0:
        print(f"[silver/cdc_places] Warning: {len(unmatched)} counties without FIPS: {unmatched}")

    # Cast prevalence to float
    df["diabetes_prev_age_adj"] = pd.to_numeric(df["data_value"], errors="coerce")

    # Cast population and year
    df["totalpopulation"] = pd.to_numeric(df.get("totalpopulation"), errors="coerce")
    df["year"] = pd.to_numeric(df.get("year"), errors="coerce")

    result = df[["county_fips", "county_name", "diabetes_prev_age_adj", "totalpopulation", "year"]].copy()
    return result


def run() -> pd.DataFrame:
    raw = load_table("bronze", "cdc_places_raw")
    df = transform_cdc_places(raw)

    check_not_empty(df, "silver/cdc_places")
    check_required_columns(df, ["county_fips", "county_name", "diabetes_prev_age_adj"], "silver/cdc_places")
    warn_null_count(df, "county_fips", "silver/cdc_places")
    warn_null_count(df, "diabetes_prev_age_adj", "silver/cdc_places")
    check_value_range(df, "diabetes_prev_age_adj", 0, 100, "silver/cdc_places")

    save_table(df, "silver", "cdc_places")
    return df
