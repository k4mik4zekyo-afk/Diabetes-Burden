"""
Visualization pipeline orchestrator (Phase 5).
Run with: python -m viz  OR  make viz

Generates 6 figures saved to outputs/figures/:
  1. choropleth_diabetes_prevalence.html — interactive county map (or static .png fallback)
  2. bar_ypll_by_race.png               — YPLL per 100k by race group
  3. bar_cost_burden_by_race.png        — Medicare cost burden by race group
  4. scatter_hispanic_vs_prevalence.png — ecological correlation: % Hispanic vs prevalence
  5. scatter_poverty_vs_ypll.png        — social determinants: % poverty vs YPLL
  6. bar_intervention_scenarios.png     — cost savings by scenario × race
  7. table_intervention_summary.png     — formatted scenario summary table
"""

from viz import choropleth, bar_charts, scatter_plots, scenario_table


def main() -> None:
    print("=" * 60)
    print("[viz] Phase 5: Visualizations")
    print("=" * 60)

    print("\n--- 1. Choropleth Map ---")
    choropleth.run()

    print("\n--- 2. Bar Charts ---")
    bar_charts.run()

    print("\n--- 3. Scatter Plots ---")
    scatter_plots.run()

    print("\n--- 4. Scenario Table ---")
    scenario_table.run()

    print("\n[viz] All figures saved to outputs/figures/")


if __name__ == "__main__":
    main()
