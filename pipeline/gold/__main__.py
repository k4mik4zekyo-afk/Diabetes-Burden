"""
Gold layer orchestrator: build analytical tables from silver data.

Usage:
    python -m pipeline.gold              # Run all gold modules
    python -m pipeline.gold --source county_burden
    python -m pipeline.gold --source disparity_by_race
    python -m pipeline.gold --source intervention_roi
"""

from __future__ import annotations

import argparse
import sys

from pipeline.gold.county_burden    import run as run_county_burden
from pipeline.gold.disparity_by_race import run as run_disparity
from pipeline.gold.intervention_roi  import run as run_intervention

SOURCE_RUNNERS = {
    "county_burden":     run_county_burden,
    "disparity_by_race": run_disparity,
    "intervention_roi":  run_intervention,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Gold analytical table pipeline")
    parser.add_argument(
        "--source",
        choices=list(SOURCE_RUNNERS),
        help="Run a single gold module only (default: all)",
    )
    args = parser.parse_args()

    print("══ Gold Layer: Analytical Tables ════════════════════")

    sources = {args.source: SOURCE_RUNNERS[args.source]} if args.source else SOURCE_RUNNERS

    results: dict[str, bool] = {}
    for name, runner in sources.items():
        print(f"\n── {name} ──────────────────────────────────────────")
        try:
            runner()
            results[name] = True
        except Exception as exc:
            print(f"[gold/{name}] FAILED: {exc}")
            results[name] = False

    print("\n══ Gold Summary ═════════════════════════════════════")
    for name, ok in results.items():
        print(f"  {'✓' if ok else '✗'}  {name}")

    failures = [n for n, ok in results.items() if not ok]
    if failures:
        sys.exit(1)
    print("\n  All gold tables built successfully.")


if __name__ == "__main__":
    main()
