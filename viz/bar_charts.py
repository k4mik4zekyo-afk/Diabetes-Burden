"""
Bar charts:
  1. YPLL per 100,000 by race group (with suppression annotation)
  2. Estimated Medicare cost burden by race group (waterfall/grouped bar)

Outputs: outputs/figures/bar_ypll_by_race.png
         outputs/figures/bar_cost_burden_by_race.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

import config
from pipeline.storage import load_table

# Consistent color palette keyed on canonical race labels
RACE_COLORS = {
    "White NH":  "#4878CF",
    "Hispanic":  "#E8735A",
    "Black":     "#6ACC65",
    "Asian/PI":  "#956CB4",
    "AIAN":      "#D5BB67",
    "Other":     "#B47CC7",
}


def _race_color_list(race_groups: list[str]) -> list[str]:
    return [RACE_COLORS.get(r, "#aaaaaa") for r in race_groups]


def plot_ypll_by_race(disparity_df: pd.DataFrame) -> None:
    """
    Horizontal bar chart of YPLL per 100,000 by race.
    Bars with NA (suppressed CDC Wonder counts) are omitted with a footnote.
    """
    df = disparity_df[["race_group", "ypll_per_100k"]].copy()
    df_plot = df.dropna(subset=["ypll_per_100k"]).copy()
    suppressed = df[df["ypll_per_100k"].isna()]["race_group"].tolist()

    df_plot = df_plot.sort_values("ypll_per_100k", ascending=True)

    fig, ax = plt.subplots(figsize=(8, 5))
    colors = _race_color_list(df_plot["race_group"].tolist())

    bars = ax.barh(df_plot["race_group"], df_plot["ypll_per_100k"],
                   color=colors, edgecolor="white", linewidth=0.5)

    # Annotate values
    for bar, val in zip(bars, df_plot["ypll_per_100k"]):
        ax.text(val + 3, bar.get_y() + bar.get_height() / 2,
                f"{val:.0f}", va="center", ha="left", fontsize=9)

    ax.set_xlabel("YPLL per 100,000 Population", fontsize=11)
    ax.set_title(
        "Years of Potential Life Lost (YPLL) per 100,000\nby Race/Ethnicity — California, 2018–2024",
        fontsize=12,
    )
    ax.set_xlim(0, df_plot["ypll_per_100k"].max() * 1.20)
    ax.spines[["top", "right"]].set_visible(False)

    footnote = (
        f"Source: CDC Wonder Underlying Cause of Death 2018–2024 (ICD-10: E10–E14). "
        f"YPLL cutoff: {config.YPLL_CUTOFF_AGE} years."
    )
    if suppressed:
        footnote += f"\n* Data suppressed (n<10) for: {', '.join(suppressed)}"
    ax.text(0, -0.14, footnote, transform=ax.transAxes, fontsize=7, color="gray",
            va="top", wrap=True)

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "bar_ypll_by_race.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/bar_charts] Saved → {out_path}")


def plot_cost_burden_by_race(disparity_df: pd.DataFrame) -> None:
    """
    Grouped bar chart: per-person annual cost + total estimated Medicare cost by race.
    Two y-axes: left = per-person cost, right = total cost (millions).
    """
    df = disparity_df[["race_group", "est_annual_cost_per_person", "est_total_medicare_cost"]].copy()
    df = df.sort_values("est_total_medicare_cost", ascending=False)

    x = np.arange(len(df))
    width = 0.35
    colors = _race_color_list(df["race_group"].tolist())

    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax2 = ax1.twinx()

    bars1 = ax1.bar(x - width / 2, df["est_annual_cost_per_person"],
                    width, label="Annual cost/person (USD)", color=colors, alpha=0.85, edgecolor="white")
    bars2 = ax2.bar(x + width / 2, df["est_total_medicare_cost"] / 1e6,
                    width, label="Total Medicare cost (M USD)", color=colors, alpha=0.50,
                    hatch="//", edgecolor="white")

    ax1.set_xticks(x)
    ax1.set_xticklabels(df["race_group"], fontsize=10)
    ax1.set_ylabel("Annual Cost per Person (USD)", fontsize=10, color="#333333")
    ax2.set_ylabel("Total Estimated Medicare Cost (Millions USD)", fontsize=10, color="#666666")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}M"))

    ax1.set_title(
        "Estimated Annual Medicare Diabetes Cost Burden by Race/Ethnicity\n"
        "California (ADA 2022 cost benchmarks + CMS beneficiary counts)",
        fontsize=12,
    )
    ax1.spines[["top"]].set_visible(False)
    ax2.spines[["top"]].set_visible(False)

    # Combined legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=9)

    footnote = (
        "Per-person cost: ADA 2022 Economic Costs of Diabetes. "
        "Total cost uses race-specific Medicare beneficiary estimates (ecological attribution). "
        "ASSUMPTION: Medicare race composition ≈ CA ACS population proportions."
    )
    ax1.text(0, -0.12, footnote, transform=ax1.transAxes, fontsize=7, color="gray", va="top")

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "bar_cost_burden_by_race.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/bar_charts] Saved → {out_path}")


def run() -> None:
    disparity_df = load_table("gold", "disparity_by_race")
    plot_ypll_by_race(disparity_df)
    plot_cost_burden_by_race(disparity_df)
