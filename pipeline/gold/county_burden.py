"""
Gold table: county_burden — one row per CA county with joined metrics.

Sources:
  - silver/cdc_places        → diabetes_prev_age_adj
  - silver/acs_demographics  → pct_hispanic, pct_black, pct_poverty, pct_uninsured
  - silver/medicare          → total_beneficiaries
  - silver/cdc_wonder_mortality → ypll_per_100k_total (aggregated across race groups)

Join key: county_fips

Derivations:
  est_diabetic_beneficiaries = total_beneficiaries × diabetes_prev_age_adj / 100
  ypll_per_100k_total = (sum_deaths_all_races / sum_pop_all_races) × 100,000 × 10

Note on YPLL denominator: summing total_deaths and total_population across all race
groups in the dual-file silver Wonder table recovers the all-origins total without
double-counting (Hispanic row = all_origins - no_hispanic; NH rows = no_hispanic).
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

AVG_AGE_AT_DEATH = 65
YPLL_PER_DEATH = config.YPLL_CUTOFF_AGE - AVG_AGE_AT_DEATH  # 10 years

_OUTPUT_COLS = [
    "county_fips", "county_name", "diabetes_prev_age_adj",
    "pct_hispanic", "pct_black", "pct_poverty", "pct_uninsured",
    "ypll_per_100k_total", "medicare_beneficiaries", "est_diabetic_beneficiaries",
]


def build_county_burden(
    places_df: pd.DataFrame,
    acs_df: pd.DataFrame,
    medicare_df: pd.DataFrame,
    wonder_df: pd.DataFrame,
) -> pd.DataFrame:
    """Join silver tables and compute county-level burden metrics."""

    places_slim = places_df[["county_fips", "county_name", "diabetes_prev_age_adj"]].copy()
    acs_slim = acs_df[[
        "county_fips", "pct_hispanic", "pct_black",
        "pct_poverty", "pct_uninsured",
    ]].copy()
    medicare_slim = medicare_df[["county_fips", "total_beneficiaries"]].copy()

    df = (
        places_slim
        .merge(acs_slim, on="county_fips", how="left")
        .merge(medicare_slim, on="county_fips", how="left")
    )

    # Estimated diabetic beneficiaries (ecological: prevalence × beneficiaries)
    df["est_diabetic_beneficiaries"] = (
        df["total_beneficiaries"] * df["diabetes_prev_age_adj"] / 100
    ).round(0)

    # YPLL total across all races (sum deaths / sum pop across race groups per county)
    if len(wonder_df) > 0:
        wonder_total = (
            wonder_df.groupby("county_fips", as_index=False)
            .agg(
                sum_deaths=("total_deaths", "sum"),
                sum_pop=("total_population", "sum"),
            )
        )
        wonder_total["ypll_per_100k_total"] = (
            wonder_total["sum_deaths"] / wonder_total["sum_pop"] * 100_000 * YPLL_PER_DEATH
        ).round(2)
        df = df.merge(
            wonder_total[["county_fips", "ypll_per_100k_total"]],
            on="county_fips", how="left",
        )
    else:
        df["ypll_per_100k_total"] = pd.NA

    df = df.rename(columns={"total_beneficiaries": "medicare_beneficiaries"})
    return df[_OUTPUT_COLS]


def run() -> pd.DataFrame:
    places   = load_table("silver", "cdc_places")
    acs      = load_table("silver", "acs_demographics")
    medicare = load_table("silver", "medicare")

    try:
        wonder = load_table("silver", "cdc_wonder_mortality")
    except FileNotFoundError:
        wonder = pd.DataFrame()

    df = build_county_burden(places, acs, medicare, wonder)

    check_not_empty(df, "gold/county_burden")
    check_required_columns(df, [
        "county_fips", "county_name", "diabetes_prev_age_adj",
        "medicare_beneficiaries", "est_diabetic_beneficiaries",
    ], "gold/county_burden")
    check_no_duplicate_keys(df, ["county_fips"], "gold/county_burden")

    save_table(df, "gold", "county_burden")
    print(f"[gold/county_burden] Saved {len(df)} rows")
    return df
