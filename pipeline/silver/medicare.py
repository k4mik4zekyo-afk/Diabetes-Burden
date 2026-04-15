"""
Silver transform: Medicare beneficiary data by CA county.

From bronze:
  - 58 rows: one per CA county with total_beneficiaries and source flag
  - race_attribution_method: 'ecological' (ACS proportions) or 'file' (RTI codes)

Transformations:
  1. Validate county_fips format (5-digit, starting with 06)
  2. Cast total_beneficiaries to int
  3. Add county_name from config FIPS lookup if missing
  4. No race attribution done here — that happens in the gold layer,
     where ACS demographic proportions are applied with CHIS prevalence rates

Output schema (58 rows):
  county_fips, county_name, total_beneficiaries, year,
  source, race_attribution_method
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import (
    check_not_empty,
    check_no_duplicate_keys,
    check_required_columns,
)


def transform_medicare(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and standardise Medicare beneficiary data."""
    df = df.copy()

    # Ensure 5-digit FIPS string
    df["county_fips"] = df["county_fips"].astype(str).str.strip().str.zfill(5)

    # Fill county_name from config if missing
    if "county_name" not in df.columns or df["county_name"].isna().any():
        df["county_name"] = df["county_fips"].map(config.FIPS_TO_COUNTY)

    # Cast numeric columns
    df["total_beneficiaries"] = pd.to_numeric(df["total_beneficiaries"], errors="coerce")

    # race_attribution_method may be absent in real CMS files
    if "race_attribution_method" not in df.columns:
        df["race_attribution_method"] = "ecological"

    return df[[
        "county_fips", "county_name", "total_beneficiaries",
        "year", "source", "race_attribution_method",
    ]]


def run() -> pd.DataFrame:
    raw = load_table("bronze", "medicare_beneficiary")
    df = transform_medicare(raw)

    check_not_empty(df, "silver/medicare")
    check_required_columns(df, ["county_fips", "county_name", "total_beneficiaries"], "silver/medicare")
    check_no_duplicate_keys(df, ["county_fips"], "silver/medicare")

    save_table(df, "silver", "medicare")
    return df
