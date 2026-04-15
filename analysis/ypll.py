"""
YPLL analysis (Phase 4, notebook 05_ypll_calculation equivalent).

Computes:
  - YPLL per 100,000 by race group (CA state level, from disparity_by_race gold table)
  - Excess YPLL vs. non-Hispanic White baseline
  - County-level YPLL ranking (from county_burden gold table)

YPLL formula (CDC standard):
  For each death: YPLL = max(0, cutoff_age − age_at_death)
  Cutoff: 75 years (config.YPLL_CUTOFF_AGE)
  Per 100k: sum(YPLL) / population × 100,000

Note: CDC Wonder mortality counts are suppressed for small strata.
  ypll_per_100k values flagged as NA represent counties/races below the
  CDC 10-death reporting threshold. See LIMITATIONS in EPI_BRIEF.md.

Outputs (saved to outputs/tables/):
  ypll_by_race.csv    — race-stratified YPLL + excess vs White NH
  ypll_by_county.csv  — county YPLL ranking (non-null counties only)
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table


def ypll_by_race(disparity_df: pd.DataFrame) -> pd.DataFrame:
    """
    Race-stratified YPLL table with excess burden vs. White NH baseline.
    Excess YPLL = race YPLL per 100k − White NH YPLL per 100k.
    """
    df = disparity_df[["race_group", "ypll_per_100k"]].copy()

    # White NH is the reference group (lowest YPLL, used as equity baseline)
    white_ypll_rows = df.loc[df["race_group"] == "White NH", "ypll_per_100k"]
    white_ypll = float(white_ypll_rows.iloc[0]) if len(white_ypll_rows) and pd.notna(white_ypll_rows.iloc[0]) else None

    if white_ypll is not None:
        df["excess_ypll_vs_white"] = (df["ypll_per_100k"] - white_ypll).round(2)
        df["excess_pct_vs_white"] = ((df["ypll_per_100k"] / white_ypll - 1) * 100).round(1)
    else:
        df["excess_ypll_vs_white"] = pd.NA
        df["excess_pct_vs_white"] = pd.NA

    df["ypll_cutoff_age"] = config.YPLL_CUTOFF_AGE
    df["data_source"] = "CDC Wonder Underlying Cause of Death 2018–2024"
    df["suppression_note"] = "NA indicates count < 10 per CDC suppression policy"

    return df


def ypll_by_county(county_df: pd.DataFrame) -> pd.DataFrame:
    """
    County-level YPLL ranking. Drops counties with suppressed/null YPLL.
    Includes sociodemographic context for reporting.
    """
    cols = [
        "county_fips", "county_name", "ypll_per_100k_total",
        "diabetes_prev_age_adj", "pct_hispanic", "pct_black",
        "pct_poverty", "pct_uninsured",
    ]
    df = (
        county_df[cols]
        .dropna(subset=["ypll_per_100k_total"])
        .sort_values("ypll_per_100k_total", ascending=False)
        .reset_index(drop=True)
    )
    df.index += 1  # 1-based rank
    df.index.name = "rank"
    return df.reset_index()


def run() -> dict[str, pd.DataFrame]:
    county_df    = load_table("gold", "county_burden")
    disparity_df = load_table("gold", "disparity_by_race")

    results = {
        "ypll_by_race":   ypll_by_race(disparity_df),
        "ypll_by_county": ypll_by_county(county_df),
    }

    for name, df in results.items():
        path = config.TABLES_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"[analysis/ypll] {name}: {len(df)} rows → {path}")

    return results
