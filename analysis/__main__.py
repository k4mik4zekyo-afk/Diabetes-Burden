"""
Analysis pipeline orchestrator (Phase 4).
Run with: python -m analysis  OR  make analysis

Executes all four analysis modules in sequence:
  1. descriptive — CA vs national, race table, county rankings
  2. ypll        — YPLL per 100k by race and county, excess burden
  3. cost_burden — Medicare cost breakdown, disparity attribution
  4. intervention — cost savings under 3 prevalence reduction scenarios

All outputs saved as CSV to outputs/tables/.
"""

from analysis import descriptive, ypll, cost_burden, intervention


def main() -> None:
    print("=" * 60)
    print("[analysis] Phase 4: Epidemiological Analysis")
    print("=" * 60)

    print("\n--- 1. Descriptive Analysis ---")
    descriptive.run()

    print("\n--- 2. YPLL Calculation ---")
    ypll.run()

    print("\n--- 3. Cost Burden Analysis ---")
    cost_burden.run()

    print("\n--- 4. Intervention Scenarios ---")
    intervention.run()

    print("\n[analysis] All outputs saved to outputs/tables/")


if __name__ == "__main__":
    main()
