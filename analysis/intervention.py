"""
Intervention scenario analysis (Phase 4, notebook 07_intervention_scenarios equivalent).

Three scenarios from gold/intervention_roi:
  A (10pct_prevalence_reduction): 10% reduction in diabetes prevalence across a race group
  B (20pct_prevalence_reduction): 20% reduction
  C (30pct_prevalence_reduction): 30% reduction

Outputs a summary table with:
  - Cost savings per scenario per race group
  - YPLL potentially recovered (proportional to prevalence reduction × excess YPLL)
  - Cumulative CA-level savings across all minority groups for each scenario

ASSUMPTION: cost savings are proportional to prevalence reduction × estimated total cost.
This is a "what if" model, not a causal estimate. All limitations documented inline.

Outputs (saved to outputs/tables/):
  intervention_scenarios.csv       — full race × scenario breakdown
  intervention_scenarios_summary.csv — scenario-level CA totals
"""

from __future__ import annotations

import pandas as pd

import config
from pipeline.storage import load_table


def build_scenario_table(roi_df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich the intervention_roi gold table with human-readable scenario labels
    and YPLL recovery estimates.
    """
    df = roi_df.copy()

    # Human-readable scenario labels
    label_map = {
        "10pct_prevalence_reduction": "Scenario A: 10% prevalence reduction",
        "20pct_prevalence_reduction": "Scenario B: 20% prevalence reduction",
        "30pct_prevalence_reduction": "Scenario C: 30% prevalence reduction",
    }
    df["scenario_label"] = df["intervention_scenario"].map(label_map)

    # Extract reduction factor from scenario name for YPLL recovery estimate
    reduction_map = {
        "10pct_prevalence_reduction": 0.10,
        "20pct_prevalence_reduction": 0.20,
        "30pct_prevalence_reduction": 0.30,
    }
    df["reduction_factor"] = df["intervention_scenario"].map(reduction_map)

    # YPLL recovery estimate: proportional reduction × excess_ypll_vs_white
    # ASSUMPTION: 1:1 reduction in YPLL with prevalence reduction (optimistic upper bound)
    df["ypll_recovered_estimate"] = (
        df["excess_ypll_vs_white"].clip(lower=0) * df["reduction_factor"]
    ).round(2)

    # Format cost savings for readability
    df["cost_savings_millions_usd"] = (df["cost_savings_estimate"] / 1_000_000).round(1)

    return df[[
        "race_group", "scenario_label", "intervention_scenario",
        "reduction_factor",
        "excess_ypll_vs_white", "ypll_recovered_estimate",
        "excess_cost_attributable",
        "cost_savings_estimate", "cost_savings_millions_usd",
    ]]


def scenario_summary(scenario_df: pd.DataFrame) -> pd.DataFrame:
    """
    CA-level rollup: total cost savings per scenario across all race groups.
    Separates minority group savings from White NH (which has no excess burden).
    """
    # Only sum minority groups (excess YPLL > 0 = those bearing disproportionate burden)
    minority_groups = ["Hispanic", "Black", "AIAN"]  # groups with higher YPLL than White NH in data

    rows = []
    for scenario, grp in scenario_df.groupby("intervention_scenario"):
        label = grp["scenario_label"].iloc[0]
        total_savings = grp["cost_savings_estimate"].sum()
        minority_savings = grp.loc[grp["race_group"].isin(minority_groups), "cost_savings_estimate"].sum()
        total_ypll = grp["ypll_recovered_estimate"].sum()

        rows.append({
            "intervention_scenario": scenario,
            "scenario_label": label,
            "total_ca_cost_savings_usd": round(total_savings, 0),
            "minority_group_savings_usd": round(minority_savings, 0),
            "total_ca_cost_savings_millions": round(total_savings / 1_000_000, 1),
            "total_ypll_recovered_per_100k": round(total_ypll, 2),
        })

    return pd.DataFrame(rows).sort_values("intervention_scenario")


def run() -> dict[str, pd.DataFrame]:
    roi_df = load_table("gold", "intervention_roi")

    scenario_df = build_scenario_table(roi_df)
    summary_df  = scenario_summary(scenario_df)

    results = {
        "intervention_scenarios": scenario_df,
        "intervention_scenarios_summary": summary_df,
    }

    for name, df in results.items():
        path = config.TABLES_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"[analysis/intervention] {name}: {len(df)} rows → {path}")

    return results
