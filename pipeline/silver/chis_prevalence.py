"""
Silver transform: CHIS (or NHIS fallback) race-stratified diabetes prevalence.

From bronze:
  - 24 rows: race_group × age_group with diabetes_prevalence (%)
  - Source is either CHIS or NHIS_2022_PROXY (marked in 'source' column)

Transformations:
  1. Standardise race_group labels to match canonical pipeline labels
  2. Validate prevalence values are in range [0, 100]
  3. Separate all-ages rows (age_group == 'all') from age-specific rows
     — the 'all' rows are what the gold layer uses for disparity analysis

Output schema:
  race_group, age_group, diabetes_prevalence, source, year
  (same as bronze but with validated/standardised race labels)
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import (
    check_not_empty,
    check_required_columns,
    check_value_range,
)

# Mapping from possible source race labels → canonical labels
# Handles both CHIS raw labels and NHIS proxy labels
CHIS_RACE_MAP: dict[str, str] = {
    "White NH":     "White NH",
    "White, Non-Hispanic": "White NH",
    "Hispanic":     "Hispanic",
    "Latino":       "Hispanic",
    "Black":        "Black",
    "Black or African American": "Black",
    "Asian/PI":     "Asian/PI",
    "Asian":        "Asian/PI",
    "Pacific Islander": "Asian/PI",
    "AIAN":         "AIAN",
    "American Indian or Alaska Native": "AIAN",
    "Other":        "Other",
    "Multiracial":  "Other",
}


def transform_chis(df: pd.DataFrame) -> pd.DataFrame:
    """Standardise race labels and validate prevalence values."""
    df = df.copy()
    df["race_group"] = df["race_group"].map(lambda r: CHIS_RACE_MAP.get(r, r))
    return df


def run() -> pd.DataFrame:
    raw = load_table("bronze", "chis_prevalence")
    df = transform_chis(raw)

    check_not_empty(df, "silver/chis")
    check_required_columns(df, ["race_group", "age_group", "diabetes_prevalence"], "silver/chis")
    check_value_range(df, "diabetes_prevalence", 0, 100, "silver/chis")

    save_table(df, "silver", "chis_prevalence")
    return df
