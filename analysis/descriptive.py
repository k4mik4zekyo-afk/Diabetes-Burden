"""
Descriptive analysis (Phase 4, notebook 04_descriptive_analysis equivalent).

Applies the JHU epidemiological problem-solving framework:
  1. Define the problem — CA prevalence vs. national benchmark
  2. Describe by person — race-stratified prevalence table
  3. Describe by place — top/bottom county ranking
  4. Describe by time — placeholder note (multi-year trend requires multi-year PLACES pull)

Outputs (saved to outputs/tables/):
  descriptive_ca_vs_national.csv   — one-row CA summary with national comparison
  descriptive_race_stratified.csv  — race-stratified prevalence and cost metrics
  descriptive_top_bottom_counties.csv — 10 highest + 10 lowest prevalence counties
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table


def ca_vs_national(county_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compare CA weighted-mean diabetes prevalence to the national benchmark.
    Weighting by Medicare beneficiaries approximates the insured adult population.
    """
    # Population-weighted CA mean using Medicare beneficiaries as proxy denominator
    total_benes = county_df["medicare_beneficiaries"].sum()
    ca_weighted_prev = (
        (county_df["diabetes_prev_age_adj"] * county_df["medicare_beneficiaries"]).sum()
        / total_benes
    )

    summary = pd.DataFrame([{
        "metric": "diabetes_prevalence_pct",
        "ca_weighted_mean": round(ca_weighted_prev, 2),
        "national_benchmark": config.NATIONAL_DIABETES_PREVALENCE,
        "ca_vs_national_diff": round(ca_weighted_prev - config.NATIONAL_DIABETES_PREVALENCE, 2),
        "ca_county_min": county_df["diabetes_prev_age_adj"].min(),
        "ca_county_max": county_df["diabetes_prev_age_adj"].max(),
        "ca_county_count": len(county_df),
        "source_national": "CDC National Diabetes Statistics Report 2022",
        "source_ca": "CDC PLACES 2022 (age-adjusted prevalence)",
    }])
    return summary


def race_stratified_table(disparity_df: pd.DataFrame) -> pd.DataFrame:
    """
    Race-stratified summary: prevalence, YPLL, cost per person, total estimated cost.
    Adds disparity ratios vs. White NH reference group.
    """
    df = disparity_df.copy()

    # Disparity ratio vs White NH (prevalence-based)
    white_prev = float(df.loc[df["race_group"] == "White NH", "diabetes_prevalence"].iloc[0])
    df["prevalence_ratio_vs_white"] = (df["diabetes_prevalence"] / white_prev).round(2)

    # Disparity ratio for YPLL (where available)
    white_ypll_row = df.loc[df["race_group"] == "White NH", "ypll_per_100k"]
    if len(white_ypll_row) > 0 and pd.notna(white_ypll_row.iloc[0]):
        white_ypll = float(white_ypll_row.iloc[0])
        df["ypll_ratio_vs_white"] = (df["ypll_per_100k"] / white_ypll).round(2)
    else:
        df["ypll_ratio_vs_white"] = pd.NA

    return df[[
        "race_group", "diabetes_prevalence", "prevalence_ratio_vs_white",
        "ypll_per_100k", "ypll_ratio_vs_white",
        "avg_age_onset", "est_annual_cost_per_person", "est_total_medicare_cost",
    ]]


def top_bottom_counties(county_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """
    Return the n highest and n lowest counties by age-adjusted diabetes prevalence.
    Adds key sociodemographic context columns for interpretation.
    """
    cols = [
        "county_fips", "county_name", "diabetes_prev_age_adj",
        "pct_hispanic", "pct_black", "pct_poverty", "pct_uninsured",
        "ypll_per_100k_total",
    ]
    sorted_df = county_df[cols].sort_values("diabetes_prev_age_adj", ascending=False)

    top = sorted_df.head(n).copy()
    top["rank_group"] = "highest"

    bottom = sorted_df.tail(n).copy()
    bottom["rank_group"] = "lowest"

    return pd.concat([top, bottom], ignore_index=True)


def run() -> dict[str, pd.DataFrame]:
    county_df   = load_table("gold", "county_burden")
    disparity_df = load_table("gold", "disparity_by_race")

    results = {
        "ca_vs_national": ca_vs_national(county_df),
        "race_stratified": race_stratified_table(disparity_df),
        "top_bottom_counties": top_bottom_counties(county_df),
    }

    for name, df in results.items():
        path = config.TABLES_DIR / f"descriptive_{name}.csv"
        df.to_csv(path, index=False)
        print(f"[analysis/descriptive] {name}: {len(df)} rows → {path}")

    return results
