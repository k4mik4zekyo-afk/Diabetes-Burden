"""
Silver transform: CDC Wonder diabetes mortality by county × race.

Supports two ingestion modes:

1. Dual-file (recommended): bronze table has 'hispanic_filter' column with values
   "all_origins" (all persons) and "no_hispanic" (non-Hispanic only).
   Hispanic deaths are derived via subtraction:
     Hispanic deaths per county×year = all_origins total - no_hispanic total
   Non-Hispanic race groups (White NH, Black, Asian/PI, AIAN, Other) come from
   the no_hispanic file — free of Hispanic contamination.

2. Legacy single-file: bronze table has no 'hispanic_filter' column.
   Race groups are mapped directly; Hispanic is unavailable.

Transformations (dual-file path):
  1. Split by hispanic_filter tag
  2. Aggregate each file to county × year totals
  3. Derive Hispanic per county × year by subtraction (clip negatives to 0)
  4. Aggregate no_hispanic rows by county × race_group across years
  5. Combine Hispanic + NH race rows
  6. Compute crude_rate_per_100k and est_ypll_per_100k (rate × 10)

YPLL estimation uses a fixed age-at-death proxy:
  avg age at death ≈ 65 years (Gregg et al. 2014; CDC MMWR Diabetes Surveillance)
  YPLL per death = cutoff_age (75) − avg_age_at_death (65) = 10 years
  YPLL per 100k = crude_rate_per_100k × 10

Output schema (county × race):
  county_fips, county_name, race_group,
  total_deaths, total_population, crude_rate_per_100k, est_ypll_per_100k
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import (
    check_not_empty,
    check_required_columns,
    warn_null_count,
)

# Avg age at death for diabetes patients — used to estimate YPLL
# Source: CDC Diabetes Surveillance System; Gregg et al. 2014
AVG_AGE_AT_DEATH = 65
YPLL_PER_DEATH = config.YPLL_CUTOFF_AGE - AVG_AGE_AT_DEATH  # = 10 years

_OUTPUT_COLS = [
    "county_fips", "county_name", "race_group",
    "total_deaths", "total_population", "crude_rate_per_100k", "est_ypll_per_100k",
]


def _map_race(raw_race: str) -> str:
    """Map CDC Wonder Single Race 6 labels to canonical pipeline labels."""
    mapping = {
        "Asian":                                           "Asian/PI",
        "Native Hawaiian or Other Pacific Islander":       "Asian/PI",
        "Black or African American":                       "Black",
        "White":                                           "White NH",
        "American Indian or Alaska Native":                "AIAN",
        "More than one race":                              "Other",
        # Legacy labels from older Wonder exports
        "Non-Hispanic White":                              "White NH",
        "Asian or Pacific Islander":                       "Asian/PI",
        "Hispanic or Latino":                              "Hispanic",
    }
    return mapping.get(raw_race.strip(), "Other")


def _empty_result() -> pd.DataFrame:
    print("[silver/cdc_wonder] Bronze table is empty — no Wonder file was ingested.")
    return pd.DataFrame(columns=_OUTPUT_COLS)


def _add_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Compute crude_rate_per_100k and est_ypll_per_100k from totals."""
    df["crude_rate_per_100k"] = (
        df["total_deaths"] / df["total_population"] * 100_000
    ).round(2)
    # ASSUMPTION: avg age at death from diabetes ≈ 65 yrs → 10 YPLL per death
    df["est_ypll_per_100k"] = (df["crude_rate_per_100k"] * YPLL_PER_DEATH).round(2)
    df["county_name"] = df["county_fips"].map(config.FIPS_TO_COUNTY)
    return df


def _transform_dual_file(df: pd.DataFrame) -> pd.DataFrame:
    """
    Dual-file Hispanic derivation.
    Hispanic = all_origins county×year totals − no_hispanic county×year totals.
    Non-Hispanic race groups come from the no_hispanic file.
    """
    df = df.copy()
    df["county_fips"] = df["county_code"].astype(str).str.strip().str.zfill(5)

    all_df = df[df["hispanic_filter"] == "all_origins"].copy()
    nh_df  = df[df["hispanic_filter"] == "no_hispanic"].copy()

    def _cy_totals(src: pd.DataFrame) -> pd.DataFrame:
        """Aggregate to county × year totals, preserving NaN when all values suppressed."""
        return (
            src.groupby(["county_fips", "year"], as_index=False)
            .agg(
                total_deaths=("deaths", lambda x: x.sum(min_count=1)),
                total_population=("population", lambda x: x.sum(min_count=1)),
            )
        )

    all_cy = _cy_totals(all_df)
    nh_cy  = _cy_totals(nh_df)

    # Inner join: derive Hispanic only where both files have county × year data
    merged = all_cy.merge(nh_cy, on=["county_fips", "year"], suffixes=("_all", "_nh"))
    merged["hisp_deaths"] = (merged["total_deaths_all"] - merged["total_deaths_nh"]).clip(lower=0)
    merged["hisp_pop"]    = (merged["total_population_all"] - merged["total_population_nh"]).clip(lower=0)

    # Aggregate Hispanic across years
    hisp = (
        merged.groupby("county_fips", as_index=False)
        .agg(
            total_deaths=("hisp_deaths", lambda x: x.sum(min_count=1)),
            total_population=("hisp_pop", lambda x: x.sum(min_count=1)),
        )
    )
    hisp["race_group"] = "Hispanic"

    # Non-Hispanic race groups from nh_df
    n_suppressed = nh_df["deaths"].isna().sum()
    if n_suppressed > 0:
        print(f"[silver/cdc_wonder] {n_suppressed} suppressed rows in no_hispanic file — treated as NaN")

    nh_df["race_group"] = nh_df["race"].apply(_map_race)
    nh_agg = (
        nh_df.groupby(["county_fips", "race_group"], as_index=False)
        .agg(
            total_deaths=("deaths", lambda x: x.sum(min_count=1)),
            total_population=("population", lambda x: x.sum(min_count=1)),
        )
    )

    COLS = ["county_fips", "race_group", "total_deaths", "total_population"]
    combined = pd.concat([hisp[COLS], nh_agg[COLS]], ignore_index=True)

    combined = _add_rates(combined)
    return combined[_OUTPUT_COLS]


def _transform_single_file(df: pd.DataFrame) -> pd.DataFrame:
    """Legacy single-file path: map race directly, no Hispanic derivation."""
    df = df.copy()
    df["county_fips"] = df["county_code"].astype(str).str.strip().str.zfill(5)
    df["race_group"] = df["race"].apply(_map_race)

    n_suppressed = df["deaths"].isna().sum()
    if n_suppressed > 0:
        print(f"[silver/cdc_wonder] {n_suppressed} rows with suppressed death counts "
              f"({n_suppressed/len(df)*100:.1f}%) — treated as NaN")

    agg = (
        df.groupby(["county_fips", "race_group"], as_index=False)
        .agg(
            total_deaths=("deaths", "sum"),
            total_population=("population", "sum"),
        )
    )

    agg = _add_rates(agg)
    return agg[_OUTPUT_COLS]


def transform_cdc_wonder(df: pd.DataFrame) -> pd.DataFrame:
    """Dispatch to dual-file or single-file transform based on bronze schema."""
    if len(df) == 0:
        return _empty_result()

    if "hispanic_filter" in df.columns:
        return _transform_dual_file(df)
    return _transform_single_file(df)


def run() -> pd.DataFrame:
    raw = load_table("bronze", "cdc_wonder_mortality")
    df = transform_cdc_wonder(raw)

    if len(df) > 0:
        check_required_columns(df, [
            "county_fips", "race_group", "crude_rate_per_100k", "est_ypll_per_100k"
        ], "silver/cdc_wonder")
        warn_null_count(df, "total_deaths", "silver/cdc_wonder")

    save_table(df, "silver", "cdc_wonder_mortality")
    return df
