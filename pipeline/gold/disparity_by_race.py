"""
Gold table: disparity_by_race — race-stratified burden metrics at CA state level.

Sources:
  - silver/chis_prevalence      → diabetes_prevalence by race (CHIS or NHIS proxy)
  - silver/cdc_wonder_mortality → ypll_per_100k by race (CA aggregate)
  - silver/acs_demographics     → CA race proportions for Medicare attribution
  - silver/medicare             → total CA Medicare beneficiaries
  - config constants            → complication rates, ADA cost benchmarks
                                 (American Diabetes Association. "Economic Costs of Diabetes in the United States in 2022."
                                  Diabetes Care 46, no. S1 (2023): S15–S43.
                                  https://professional.diabetes.org/sites/default/files/media/cost_of_diabetes_2022.pdf)

Derivations:
  ypll_per_100k (CA level) = sum(county total_deaths) / sum(county total_pop) × 100k × 10
  est_annual_cost_per_person = cost_no_comp × (1 − comp_rate) + cost_with_comp × comp_rate
  est_total_medicare_cost:
    ASSUMPTION: race composition of Medicare ≈ general CA population (ACS proportions).
    est_diabetic_benes_race = ca_total_benes × pct_race × diabetes_prevalence / 100
    est_total_medicare_cost = est_diabetic_benes × est_annual_cost_per_person

Output schema (6 rows, one per canonical race group):
  race_group, diabetes_prevalence, ypll_per_100k, avg_age_onset,
  est_annual_cost_per_person, est_total_medicare_cost
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import check_not_empty, check_required_columns

AVG_AGE_AT_DEATH = 65
YPLL_PER_DEATH = config.YPLL_CUTOFF_AGE - AVG_AGE_AT_DEATH  # 10 years

# Average age of diabetes onset by race group.
# ASSUMPTION: from published literature (Spanakis & Golden 2013; CDC Diabetes Surveillance).
# Cited as proxies — not computed from this dataset.
AVG_AGE_ONSET: dict[str, float] = {
    "White NH":  55.0,
    "Hispanic":  47.0,
    "Black":     46.0,
    "Asian/PI":  44.0,
    "AIAN":      43.0,
    "Other":     50.0,
}


def _weighted_cost(race: str) -> float:
    """Weighted annual cost per diabetic person based on complication rate."""
    comp_rate = config.COMPLICATION_RATES.get(race, 0.36)
    return (
        config.COST_NO_COMPLICATIONS * (1 - comp_rate)
        + config.COST_WITH_COMPLICATIONS * comp_rate
    )


def build_disparity_by_race(
    chis_df: pd.DataFrame,
    wonder_df: pd.DataFrame,
    acs_df: pd.DataFrame,
    medicare_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute race-stratified disparity metrics at CA state level."""

    # Start with canonical race groups
    df = pd.DataFrame({"race_group": config.RACE_GROUPS})

    # 1. Diabetes prevalence (CHIS/NHIS all-age rows)
    prev = chis_df[chis_df["age_group"] == "all"][["race_group", "diabetes_prevalence"]].copy()
    df = df.merge(prev, on="race_group", how="left")
    # Fill missing races with NHIS national estimate
    nhis_fill = df["diabetes_prevalence"].isna()
    df.loc[nhis_fill, "diabetes_prevalence"] = df.loc[nhis_fill, "race_group"].map(
        config.NHIS_DIABETES_PREVALENCE
    )

    # 2. YPLL per 100k by race (CA aggregate from Wonder)
    if len(wonder_df) > 0:
        ypll = (
            wonder_df.groupby("race_group", as_index=False)
            .agg(
                sum_deaths=("total_deaths", "sum"),
                sum_pop=("total_population", "sum"),
            )
        )
        ypll["ypll_per_100k"] = (
            ypll["sum_deaths"] / ypll["sum_pop"] * 100_000 * YPLL_PER_DEATH
        ).round(2)
        df = df.merge(ypll[["race_group", "ypll_per_100k"]], on="race_group", how="left")
    else:
        df["ypll_per_100k"] = pd.NA

    # 3. Average age at onset (literature values, see module docstring)
    df["avg_age_onset"] = df["race_group"].map(AVG_AGE_ONSET)

    # 4. Annual cost per person (ADA 2022 + race-specific complication rates)
    df["est_annual_cost_per_person"] = df["race_group"].map(_weighted_cost).round(0)

    # 5. Estimated total Medicare cost
    # ASSUMPTION: race composition of Medicare ≈ general CA population (ecological attribution)
    total_pop = acs_df["total_population"].sum()
    ca_total_benes = medicare_df["total_beneficiaries"].sum()

    # CA-level race proportions from ACS (weighted by county population)
    pct_race: dict[str, float] = {
        "Hispanic": float((acs_df["total_population"] * acs_df["pct_hispanic"] / 100).sum() / total_pop * 100),
        "Black":    float((acs_df["total_population"] * acs_df["pct_black"] / 100).sum() / total_pop * 100),
        "White NH": float((acs_df["total_population"] * acs_df["pct_white_nh"] / 100).sum() / total_pop * 100),
        "Asian/PI": float((acs_df["total_population"] * acs_df["pct_asian"] / 100).sum() / total_pop * 100),
    }
    other_pct = max(0.0, 100.0 - sum(pct_race.values()))
    # Split residual (AIAN + Other) using approximate CA composition
    pct_race["AIAN"]  = round(other_pct * 0.40, 2)
    pct_race["Other"] = round(other_pct * 0.60, 2)

    def _est_total_cost(row: pd.Series) -> float:
        pct = pct_race.get(row["race_group"], 0.0)
        est_benes = ca_total_benes * pct / 100
        est_diabetic = est_benes * float(row["diabetes_prevalence"]) / 100
        return round(est_diabetic * float(row["est_annual_cost_per_person"]), 0)

    df["est_total_medicare_cost"] = df.apply(_est_total_cost, axis=1)

    return df[[
        "race_group", "diabetes_prevalence", "ypll_per_100k", "avg_age_onset",
        "est_annual_cost_per_person", "est_total_medicare_cost",
    ]]


def run() -> pd.DataFrame:
    chis     = load_table("silver", "chis_prevalence")
    acs      = load_table("silver", "acs_demographics")
    medicare = load_table("silver", "medicare")

    try:
        wonder = load_table("silver", "cdc_wonder_mortality")
    except FileNotFoundError:
        wonder = pd.DataFrame()

    df = build_disparity_by_race(chis, wonder, acs, medicare)

    check_not_empty(df, "gold/disparity_by_race")
    check_required_columns(df, [
        "race_group", "diabetes_prevalence", "est_annual_cost_per_person", "est_total_medicare_cost",
    ], "gold/disparity_by_race")

    save_table(df, "gold", "disparity_by_race")
    print(f"[gold/disparity_by_race] Saved {len(df)} rows")
    return df
