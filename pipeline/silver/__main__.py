"""
Silver layer orchestrator.
Reads bronze parquet tables, applies transformations, saves to data/silver/.

Usage:
    python -m pipeline.silver              # Run all transforms
    python -m pipeline.silver --source cdc_places
    python -m pipeline.silver --source acs
    python -m pipeline.silver --source cdc_wonder
    python -m pipeline.silver --source chis
    python -m pipeline.silver --source medicare
"""

from __future__ import annotations

import argparse
import sys

from pipeline.silver.cdc_places      import run as run_cdc_places
from pipeline.silver.acs_demographics import run as run_acs
from pipeline.silver.cdc_wonder      import run as run_cdc_wonder
from pipeline.silver.chis_prevalence import run as run_chis
from pipeline.silver.medicare        import run as run_medicare


def _wrap(name: str, fn):
    print(f"\n── {name} ────────────────────────────────────────────")
    try:
        fn()
        return True
    except Exception as exc:
        print(f"[silver/{name}] FAILED: {exc}")
        return False


SOURCE_MAP = {
    "cdc_places":  ("CDC PLACES",      run_cdc_places),
    "acs":         ("ACS Demographics", run_acs),
    "cdc_wonder":  ("CDC Wonder",       run_cdc_wonder),
    "chis":        ("CHIS Prevalence",  run_chis),
    "medicare":    ("Medicare",         run_medicare),
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Silver transformation pipeline")
    parser.add_argument(
        "--source",
        choices=list(SOURCE_MAP),
        help="Transform a single source (default: all)",
    )
    args = parser.parse_args()

    print("══ Silver Layer: Transformations ═════════════════════")

    sources = {k: v for k, v in SOURCE_MAP.items()} if not args.source \
              else {args.source: SOURCE_MAP[args.source]}

    results = {k: _wrap(label, fn) for k, (label, fn) in sources.items()}

    print("\n══ Silver Summary ════════════════════════════════════")
    for name, ok in results.items():
        print(f"  {'✓' if ok else '✗'}  {name}")

    failures = [n for n, ok in results.items() if not ok]
    if failures:
        print(f"\n  {len(failures)} transform(s) failed: {failures}")
        sys.exit(1)
    else:
        print("\n  All transforms completed successfully.")


if __name__ == "__main__":
    main()
