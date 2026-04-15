"""
Cost burden analysis (Phase 4, notebook 06_cost_burden equivalent).

Methodology:
  Step 1: Estimated diabetic Medicare beneficiaries by race
    = CA Medicare total × race_pct (ACS) × race_specific_prevalence (CHIS/NHIS)
    ASSUMPTION: race composition of Medicare ≈ CA general population (ecological attribution)

  Step 2: Per-person annual cost (ADA 2022 benchmarks)
    Weighted average = cost_no_complications × (1 − comp_rate)
                     + cost_with_complications × comp_rate
    Cost figures ($13,000 uncomplicated, $26,000 with complications) are from:
    American Diabetes Association. "Economic Costs of Diabetes in the United States in 2022."
    Diabetes Care 46, no. S1 (2023): S15–S43.
    https://professional.diabetes.org/sites/default/files/media/cost_of_diabetes_2022.pdf
    Complication rates from ADA 2022 + Cowie et al. 2019 (see config.py)

  Step 3: Total cost = diabetic beneficiaries × per-person cost

  Step 4: Excess cost vs. White NH
    Disparity dollar gap = (cost_per_person_race − cost_per_person_white) × est_benes_race

All dollar figures are annual estimates in 2022 USD.

Outputs (saved to outputs/tables/):
  cost_burden_by_race.csv   — full cost breakdown with disparity metrics
  cost_burden_summary.csv   — total CA Medicare diabetes cost + disparity total
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table


def cost_by_race(disparity_df: pd.DataFrame) -> pd.DataFrame:
    """
    Build detailed cost burden table from the disparity_by_race gold table.
    Adds absolute and relative disparity measures vs. White NH baseline.
    """
    df = disparity_df.copy()

    # White NH baseline cost per person
    white_row = df[df["race_group"] == "White NH"]
    white_cost_pp = float(white_row["est_annual_cost_per_person"].iloc[0]) if len(white_row) else float(config.COST_NO_COMPLICATIONS * 0.66 + config.COST_WITH_COMPLICATIONS * 0.34)

    # Excess cost per person vs White NH
    df["excess_cost_per_person_vs_white"] = (
        df["est_annual_cost_per_person"] - white_cost_pp
    ).round(0)

    # Cost ratio vs White NH
    df["cost_ratio_vs_white"] = (
        df["est_annual_cost_per_person"] / white_cost_pp
    ).round(3)

    # Share of total CA Medicare diabetes cost
    total_cost = df["est_total_medicare_cost"].sum()
    df["pct_of_total_ca_cost"] = (
        df["est_total_medicare_cost"] / total_cost * 100
    ).round(1)

    # Complication rate for reference
    df["complication_rate"] = df["race_group"].map(config.COMPLICATION_RATES)

    return df[[
        "race_group",
        "diabetes_prevalence",
        "complication_rate",
        "est_annual_cost_per_person",
        "excess_cost_per_person_vs_white",
        "cost_ratio_vs_white",
        "est_total_medicare_cost",
        "pct_of_total_ca_cost",
    ]]


def cost_summary(cost_df: pd.DataFrame) -> pd.DataFrame:
    """
    Single-row CA-level summary: total estimated Medicare diabetes cost
    and attributable disparity (cost above White NH rate).
    """
    white_cost = float(cost_df.loc[cost_df["race_group"] == "White NH", "est_annual_cost_per_person"].iloc[0])

    # Total CA Medicare diabetes cost across all races
    total_ca_cost = cost_df["est_total_medicare_cost"].sum()

    # Cost if all races had White NH per-person cost (counterfactual)
    # ASSUMPTION: this is an approximation — disparity-attributable cost is an upper bound
    white_prev = float(cost_df.loc[cost_df["race_group"] == "White NH", "diabetes_prevalence"].iloc[0])
    disparity_excess = (
        (cost_df["est_annual_cost_per_person"] - white_cost)
        .clip(lower=0)   # only count races with higher cost than White NH
    )
    # Can't directly compute benes_by_race here without re-deriving; use proportion approach
    # disparity_total = sum over races of (excess_cost_pp × share_of_total_cost / avg_cost_pp)
    avg_cost = (cost_df["est_annual_cost_per_person"] * cost_df["est_total_medicare_cost"]).sum() / total_ca_cost
    est_total_diabetic_benes = total_ca_cost / avg_cost
    disparity_benes = disparity_excess / cost_df["est_annual_cost_per_person"] * cost_df["est_total_medicare_cost"] / cost_df["est_annual_cost_per_person"]
    disparity_cost = (disparity_excess * cost_df["est_total_medicare_cost"] / cost_df["est_annual_cost_per_person"]).sum()

    return pd.DataFrame([{
        "total_ca_medicare_diabetes_cost_usd": round(total_ca_cost, 0),
        "est_total_diabetic_beneficiaries": round(est_total_diabetic_benes, 0),
        "disparity_attributable_cost_usd": round(disparity_cost, 0),
        "disparity_pct_of_total": round(disparity_cost / total_ca_cost * 100, 1),
        "cost_benchmark_source": "ADA Economic Costs of Diabetes 2022",
        "prevalence_source": "CDC National Diabetes Statistics Report 2022 (NHIS proxy)",
        "note": "Ecological attribution — race composition assumed proportional to ACS CA population",
    }])


def run() -> dict[str, pd.DataFrame]:
    disparity_df = load_table("gold", "disparity_by_race")

    cost_df = cost_by_race(disparity_df)
    summary_df = cost_summary(cost_df)

    results = {
        "cost_burden_by_race": cost_df,
        "cost_burden_summary": summary_df,
    }

    for name, df in results.items():
        path = config.TABLES_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"[analysis/cost_burden] {name}: {len(df)} rows → {path}")

    return results
