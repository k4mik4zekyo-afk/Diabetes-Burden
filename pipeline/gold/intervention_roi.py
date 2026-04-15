"""
Gold table: intervention_roi — cost savings and YPLL recovery under 3 scenarios.

Source: gold/disparity_by_race

For each race group × 3 intervention scenarios:
  Scenario A: 10% reduction in diabetes prevalence
  Scenario B: 20% reduction in diabetes prevalence
  Scenario C: 30% reduction in diabetes prevalence

Derivations:
  excess_ypll_vs_white = ypll_per_100k_race - ypll_per_100k_white_nh
  excess_cost_attributable = (est_annual_cost_per_person_race - est_annual_cost_per_person_white) × est_diabetic_benes_race
    (simplified to per-person cost gap, documented as limitation)
  cost_savings_estimate = intervention_reduction × est_total_medicare_cost

Note: This is a quantified "what if" model, not a clinical causal estimate.
All assumptions are documented inline (see CLAUDE.md).

Output schema (6 race groups × 3 scenarios = 18 rows):
  race_group, excess_ypll_vs_white, excess_cost_attributable,
  intervention_scenario, cost_savings_estimate
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table, save_table
from pipeline.validation import check_not_empty, check_required_columns

# Three intervention scenarios: reduction in diabetes prevalence
SCENARIOS: dict[str, float] = {
    "10pct_prevalence_reduction": 0.10,
    "20pct_prevalence_reduction": 0.20,
    "30pct_prevalence_reduction": 0.30,
}


def build_intervention_roi(disparity_df: pd.DataFrame) -> pd.DataFrame:
    """Build ROI table from the disparity_by_race gold table."""

    # White NH baseline (reference group for excess computation)
    white_row = disparity_df[disparity_df["race_group"] == "White NH"]
    white_ypll = float(white_row["ypll_per_100k"].iloc[0]) if len(white_row) > 0 and pd.notna(white_row["ypll_per_100k"].iloc[0]) else None
    white_cost_pp = float(white_row["est_annual_cost_per_person"].iloc[0]) if len(white_row) > 0 else config.COST_NO_COMPLICATIONS * (1 - 0.34) + config.COST_WITH_COMPLICATIONS * 0.34

    rows = []
    for _, race_row in disparity_df.iterrows():
        race = race_row["race_group"]
        ypll = race_row["ypll_per_100k"]
        cost_pp = float(race_row["est_annual_cost_per_person"])
        total_cost = float(race_row["est_total_medicare_cost"])

        # Excess YPLL vs White NH baseline
        if pd.notna(ypll) and white_ypll is not None:
            excess_ypll = round(float(ypll) - white_ypll, 2)
        else:
            excess_ypll = pd.NA

        # Excess cost per person vs White NH (disparity component)
        excess_cost_pp = round(cost_pp - white_cost_pp, 0)

        for scenario_name, reduction in SCENARIOS.items():
            rows.append({
                "race_group": race,
                "excess_ypll_vs_white": excess_ypll,
                "excess_cost_attributable": excess_cost_pp,
                "intervention_scenario": scenario_name,
                "cost_savings_estimate": round(total_cost * reduction, 0),
            })

    return pd.DataFrame(rows)


def run() -> pd.DataFrame:
    disparity = load_table("gold", "disparity_by_race")
    df = build_intervention_roi(disparity)

    check_not_empty(df, "gold/intervention_roi")
    check_required_columns(df, [
        "race_group", "intervention_scenario", "cost_savings_estimate",
    ], "gold/intervention_roi")

    save_table(df, "gold", "intervention_roi")
    print(f"[gold/intervention_roi] Saved {len(df)} rows")
    return df
