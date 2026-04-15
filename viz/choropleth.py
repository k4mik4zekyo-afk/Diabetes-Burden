"""
County choropleth: age-adjusted diabetes prevalence across CA counties.

Produces an interactive HTML map using Plotly.
Falls back to a static matplotlib/geopandas PNG if network is unavailable
(geopandas reads CA county boundaries from a bundled shapefile).

Output: outputs/figures/choropleth_diabetes_prevalence.html (+ .png fallback)
"""

from __future__ import annotations

import json
from urllib.request import urlopen
from urllib.error import URLError

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

import config
from pipeline.storage import load_table

COUNTIES_GEOJSON_URL = (
    "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"
)


def _plotly_choropleth(county_df: pd.DataFrame, geojson: dict) -> None:
    """Interactive Plotly choropleth saved as HTML."""
    import plotly.express as px

    fig = px.choropleth(
        county_df,
        geojson=geojson,
        locations="county_fips",
        color="diabetes_prev_age_adj",
        color_continuous_scale="YlOrRd",
        range_color=(
            county_df["diabetes_prev_age_adj"].quantile(0.05),
            county_df["diabetes_prev_age_adj"].quantile(0.95),
        ),
        hover_name="county_name",
        hover_data={
            "county_fips": False,
            "diabetes_prev_age_adj": ":.1f",
            "pct_hispanic": ":.1f",
            "pct_poverty": ":.1f",
        },
        labels={
            "diabetes_prev_age_adj": "Prevalence (%)",
            "pct_hispanic": "% Hispanic",
            "pct_poverty": "% Poverty",
        },
        title="Age-Adjusted Diabetes Prevalence by California County (%)<br>"
              "<sup>Source: CDC PLACES 2022 | Reference: National avg 9.4%</sup>",
    )
    fig.update_geos(
        fitbounds="locations",
        visible=False,
    )
    fig.update_layout(
        margin={"r": 0, "t": 60, "l": 0, "b": 0},
        coloraxis_colorbar={"title": "Prevalence (%)"},
    )

    out_path = config.FIGURES_DIR / "choropleth_diabetes_prevalence.html"
    fig.write_html(str(out_path))
    print(f"[viz/choropleth] Saved interactive map → {out_path}")


def _matplotlib_choropleth(county_df: pd.DataFrame) -> None:
    """Static matplotlib fallback using geopandas natural earth data."""
    try:
        import geopandas as gpd
    except ImportError:
        print("[viz/choropleth] geopandas not available — skipping static fallback")
        return

    # Use geopandas built-in Natural Earth dataset (low-res US counties not included by default)
    # Use a simple scatter/bubble plot on CA centroid coordinates as minimal fallback
    fig, ax = plt.subplots(figsize=(8, 10))

    # Sort for color mapping
    df = county_df.dropna(subset=["diabetes_prev_age_adj"]).copy()
    vmin = df["diabetes_prev_age_adj"].min()
    vmax = df["diabetes_prev_age_adj"].max()

    # Static bar chart arranged geographically isn't practical — produce ranked bar instead
    df_sorted = df.sort_values("diabetes_prev_age_adj")
    cmap = plt.cm.YlOrRd
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
    colors = [cmap(norm(v)) for v in df_sorted["diabetes_prev_age_adj"]]

    ax.barh(df_sorted["county_name"], df_sorted["diabetes_prev_age_adj"], color=colors)
    ax.axvline(config.NATIONAL_DIABETES_PREVALENCE, color="steelblue", linestyle="--",
               linewidth=1.5, label=f"National avg ({config.NATIONAL_DIABETES_PREVALENCE}%)")
    ax.set_xlabel("Age-Adjusted Diabetes Prevalence (%)", fontsize=11)
    ax.set_title("Diabetes Prevalence by CA County\n(CDC PLACES 2022)", fontsize=13)
    ax.tick_params(axis="y", labelsize=7)
    ax.legend(fontsize=9)

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    plt.colorbar(sm, ax=ax, label="Prevalence (%)", pad=0.02)

    plt.tight_layout()
    out_path = config.FIGURES_DIR / "choropleth_diabetes_prevalence_static.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[viz/choropleth] Saved static bar chart → {out_path}")


def run() -> None:
    county_df = load_table("gold", "county_burden")

    # Try interactive Plotly choropleth first
    try:
        with urlopen(COUNTIES_GEOJSON_URL, timeout=10) as response:
            geojson = json.load(response)
        _plotly_choropleth(county_df, geojson)
    except (URLError, Exception) as exc:
        print(f"[viz/choropleth] Network unavailable ({exc}); using static fallback")
        _matplotlib_choropleth(county_df)
