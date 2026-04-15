"""
Intervention scenario visualization: formatted summary table + grouped bar chart.

  1. Grouped bar chart: cost savings by race group × scenario
  2. Matplotlib rendered table: scenario-level CA totals

Outputs: outputs/figures/bar_intervention_scenarios.png
         outputs/figures/table_intervention_summary.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

import config
from pipeline.storage import load_table

SCENARIO_COLORS = {
    "10pct_prevalence_reduction": "#AED6F1",
    "20pct_prevalence_reduction": "#5DADE2",
    "30pct_prevalence_reduction": "#1A5276",
}

SCENARIO_LABELS = {
    "10pct_prevalence_reduction": "10% reduction",
    "20pct_prevalence_reduction": "20% reduction",
    "30pct_prevalence_reduction": "30% reduction",
}


def plot_cost_savings_bar(roi_df: pd.DataFrame) -> None:
    """
    Grouped bar chart: estimated Medicare cost savings (millions USD)
    by race group × intervention scenario.
    """
    df = roi_df.copy()
    df["cost_savings_M"] = df["cost_savings_estimate"] / 1e6

    race_groups = config.RACE_GROUPS
    scenarios   = list(SCENARIO_LABELS.keys())
    x = np.arange(len(race_groups))
    width = 0.25

    fig, ax = plt.subplots(figsize=(11, 6))

    for i, scenario in enumerate(scenarios):
        subset = df[df["intervention_scenario"] == scenario].set_index("race_group")
        values = [subset.loc[r, "cost_savings_M"] if r in subset.index else 0.0 for r in race_groups]
        offset = (i - 1) * width
        bars = ax.bar(x + offset, values, width,
                      label=SCENARIO_LABELS[scenario],
                      color=SCENARIO_COLORS[scenario],
                      edgecolor="white", linewidth=0.5)
        # Annotate top bar only (30% scenario)
        if scenario == "30pct_prevalence_reduction":
            for bar, val in zip(bars, values):
                if val > 10:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                            f"${val:.0f}M", ha="center", va="bottom", fontsize=7, color="#1A5276")

    ax.set_xticks(x)
    ax.set_xticklabels(race_groups, fontsize=10)
    ax.set_ylabel("Estimated Medicare Cost Savings (Millions USD)", fontsize=10)
    ax.set_title(
        "Projected Medicare Cost Savings by Race Group & Intervention Scenario\n"
        "California (ADA 2022 cost benchmarks; proportional reduction model)",
        fontsize=12,
    )
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}M"))
    ax.legend(title="Prevalence Reduction", fontsize=9, title_fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    footnote = (
        "ASSUMPTION: cost savings proportional to prevalence reduction × estimated total Medicare cost. "
        "This is a 'what if' model, not a causal estimate. See EPI_BRIEF.md for limitations."
    )
    ax.text(0, -0.11, footnote, transform=ax.transAxes, fontsize=7, color="gray", va="top")

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "bar_intervention_scenarios.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/scenario_table] Saved → {out_path}")


def plot_summary_table(roi_df: pd.DataFrame) -> None:
    """
    Render a formatted matplotlib table showing CA-level scenario summary.
    Rows = scenarios; columns = total savings, minority savings, YPLL recovered.
    """
    # Build summary: sum across race groups per scenario
    minority_groups = ["Hispanic", "Black", "AIAN"]

    rows = []
    for scenario in ["10pct_prevalence_reduction", "20pct_prevalence_reduction", "30pct_prevalence_reduction"]:
        grp = roi_df[roi_df["intervention_scenario"] == scenario]
        total_savings = grp["cost_savings_estimate"].sum()
        minority_savings = grp.loc[grp["race_group"].isin(minority_groups), "cost_savings_estimate"].sum()

        excess_ypll_col = grp["excess_ypll_vs_white"].clip(lower=0)
        reduction_factor = {"10pct_prevalence_reduction": 0.10,
                            "20pct_prevalence_reduction": 0.20,
                            "30pct_prevalence_reduction": 0.30}[scenario]
        ypll_recovered = (excess_ypll_col * reduction_factor).sum()

        rows.append([
            SCENARIO_LABELS[scenario],
            f"${total_savings / 1e9:.2f}B",
            f"${minority_savings / 1e9:.2f}B",
            f"{ypll_recovered:.1f}",
        ])

    col_labels = [
        "Scenario",
        "Total CA\nCost Savings",
        "Minority Group\nCost Savings",
        "Total Excess YPLL\nRecovered (per 100k)",
    ]

    fig, ax = plt.subplots(figsize=(10, 3))
    ax.axis("off")

    tbl = ax.table(
        cellText=rows,
        colLabels=col_labels,
        loc="center",
        cellLoc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.scale(1.2, 2.0)

    # Style header row
    for j in range(len(col_labels)):
        tbl[(0, j)].set_facecolor("#2C3E50")
        tbl[(0, j)].set_text_props(color="white", fontweight="bold")

    # Alternate row shading
    for i in range(1, len(rows) + 1):
        color = "#EBF5FB" if i % 2 == 0 else "white"
        for j in range(len(col_labels)):
            tbl[(i, j)].set_facecolor(color)

    ax.set_title(
        "Intervention Scenario Summary — California Medicare Diabetes Cost & YPLL",
        fontsize=11, pad=20,
    )
    footnote = (
        "Minority groups: Hispanic, Black, AIAN. "
        "Cost savings are proportional estimates; YPLL recovery assumes 1:1 prevalence–YPLL relationship."
    )
    fig.text(0.5, 0.01, footnote, ha="center", fontsize=7, color="gray")

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "table_intervention_summary.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/scenario_table] Saved → {out_path}")


def run() -> None:
    roi_df = load_table("gold", "intervention_roi")
    plot_cost_savings_bar(roi_df)
    plot_summary_table(roi_df)
