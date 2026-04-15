"""
Scatter plots (ecological correlation at county level):
  1. % Hispanic population vs. age-adjusted diabetes prevalence
  2. % below poverty line vs. YPLL per 100,000 (counties with non-suppressed YPLL only)

These are ecological correlations — county-level associations cannot establish
individual-level causation (ecological fallacy). This is documented in EPI_BRIEF.md.

Outputs: outputs/figures/scatter_hispanic_vs_prevalence.png
         outputs/figures/scatter_poverty_vs_ypll.png
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

import config
from pipeline.storage import load_table


def _add_regression_line(ax: plt.Axes, x: pd.Series, y: pd.Series, color: str = "steelblue") -> float:
    """Add OLS regression line; return r-squared."""
    mask = x.notna() & y.notna()
    xv, yv = x[mask].values, y[mask].values
    if len(xv) < 3:
        return float("nan")
    m, b = np.polyfit(xv, yv, 1)
    xline = np.linspace(xv.min(), xv.max(), 100)
    ax.plot(xline, m * xline + b, color=color, linewidth=1.5, linestyle="--", alpha=0.8)
    # R²
    yhat = m * xv + b
    ss_res = ((yv - yhat) ** 2).sum()
    ss_tot = ((yv - yv.mean()) ** 2).sum()
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return round(r2, 3)


def plot_hispanic_vs_prevalence(county_df: pd.DataFrame) -> None:
    """Scatter: county % Hispanic vs. age-adjusted diabetes prevalence."""
    df = county_df.dropna(subset=["pct_hispanic", "diabetes_prev_age_adj"]).copy()

    # Size bubbles by Medicare beneficiary count (proxy for county population)
    size_scale = df["medicare_beneficiaries"] / df["medicare_beneficiaries"].max() * 300 + 20

    fig, ax = plt.subplots(figsize=(9, 6))

    scatter = ax.scatter(
        df["pct_hispanic"], df["diabetes_prev_age_adj"],
        s=size_scale, alpha=0.65, c=df["pct_poverty"],
        cmap="Oranges", edgecolors="white", linewidths=0.5,
    )

    r2 = _add_regression_line(ax, df["pct_hispanic"], df["diabetes_prev_age_adj"])

    # Label notable outliers (top 5 by prevalence)
    top5 = df.nlargest(5, "diabetes_prev_age_adj")
    for _, row in top5.iterrows():
        ax.annotate(
            row["county_name"],
            xy=(row["pct_hispanic"], row["diabetes_prev_age_adj"]),
            xytext=(5, 3), textcoords="offset points", fontsize=7, color="#555555",
        )

    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label("% Below Poverty Line", fontsize=9)

    ax.axhline(config.NATIONAL_DIABETES_PREVALENCE, color="steelblue", linestyle=":",
               linewidth=1, alpha=0.7, label=f"National avg ({config.NATIONAL_DIABETES_PREVALENCE}%)")

    ax.set_xlabel("County % Hispanic Population (ACS 2022)", fontsize=11)
    ax.set_ylabel("Age-Adjusted Diabetes Prevalence % (CDC PLACES 2022)", fontsize=11)
    ax.set_title(
        "County % Hispanic Population vs. Diabetes Prevalence\n"
        "California Counties (bubble size = Medicare beneficiaries)",
        fontsize=12,
    )
    if not np.isnan(r2):
        ax.text(0.02, 0.96, f"R² = {r2:.3f}", transform=ax.transAxes,
                fontsize=9, va="top", color="steelblue")
    ax.legend(fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    footnote = (
        "Ecological correlation: county-level association only. "
        "Cannot infer individual-level causation (ecological fallacy)."
    )
    ax.text(0, -0.11, footnote, transform=ax.transAxes, fontsize=7, color="gray", va="top")

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "scatter_hispanic_vs_prevalence.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/scatter_plots] Saved → {out_path}")


def plot_poverty_vs_ypll(county_df: pd.DataFrame) -> None:
    """Scatter: county % poverty vs. YPLL per 100,000 (non-suppressed counties only)."""
    df = county_df.dropna(subset=["pct_poverty", "ypll_per_100k_total"]).copy()

    if len(df) < 5:
        print(f"[viz/scatter_plots] Only {len(df)} counties with non-suppressed YPLL — skipping poverty scatter")
        return

    size_scale = df["medicare_beneficiaries"] / df["medicare_beneficiaries"].max() * 300 + 20

    fig, ax = plt.subplots(figsize=(9, 6))

    scatter = ax.scatter(
        df["pct_poverty"], df["ypll_per_100k_total"],
        s=size_scale, alpha=0.65, c=df["pct_uninsured"],
        cmap="Blues", edgecolors="white", linewidths=0.5,
    )

    r2 = _add_regression_line(ax, df["pct_poverty"], df["ypll_per_100k_total"])

    # Label top 5 by YPLL
    top5 = df.nlargest(5, "ypll_per_100k_total")
    for _, row in top5.iterrows():
        ax.annotate(
            row["county_name"],
            xy=(row["pct_poverty"], row["ypll_per_100k_total"]),
            xytext=(5, 3), textcoords="offset points", fontsize=7, color="#555555",
        )

    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label("% Uninsured", fontsize=9)

    ax.set_xlabel("County % Below Poverty Line (ACS 2022)", fontsize=11)
    ax.set_ylabel("YPLL per 100,000 — Diabetes Mortality (CDC Wonder 2018–2024)", fontsize=11)
    ax.set_title(
        "County % Poverty vs. Diabetes YPLL per 100,000\n"
        f"California Counties with non-suppressed YPLL (n={len(df)})",
        fontsize=12,
    )
    if not np.isnan(r2):
        ax.text(0.02, 0.96, f"R² = {r2:.3f}", transform=ax.transAxes,
                fontsize=9, va="top", color="steelblue")
    ax.spines[["top", "right"]].set_visible(False)

    footnote = (
        f"YPLL suppressed for {58 - len(df)} counties (CDC death count < 10 threshold). "
        "Bubble size = Medicare beneficiaries. Social determinants frame."
    )
    ax.text(0, -0.11, footnote, transform=ax.transAxes, fontsize=7, color="gray", va="top")

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "scatter_poverty_vs_ypll.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/scatter_plots] Saved → {out_path}")


def run() -> None:
    county_df = load_table("gold", "county_burden")
    plot_hispanic_vs_prevalence(county_df)
    plot_poverty_vs_ypll(county_df)
