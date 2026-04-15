"""
Bronze layer orchestrator.
Runs all five ingestion modules and saves results to data/bronze/.

Usage:
    python -m pipeline.bronze              # Run all sources
    python -m pipeline.bronze --source cdc_places
    python -m pipeline.bronze --source acs
    python -m pipeline.bronze --source cdc_wonder
    python -m pipeline.bronze --source chis
    python -m pipeline.bronze --source medicare
"""

from __future__ import annotations

import argparse
import sys

from pipeline.bronze.cdc_places     import ingest_cdc_places
from pipeline.bronze.acs_demographics import ingest_acs
from pipeline.bronze.cdc_wonder     import ingest_cdc_wonder
from pipeline.bronze.chis_prevalence import ingest_chis
from pipeline.bronze.medicare       import ingest_medicare
from pipeline.storage               import save_table
from pipeline.validation            import (
    check_not_empty,
    check_required_columns,
    DataValidationError,
)
import config


def run_cdc_places() -> bool:
    print("\n── CDC PLACES ────────────────────────────────────────")
    try:
        df = ingest_cdc_places()
        check_not_empty(df, "cdc_places_raw")
        check_required_columns(df, ["stateabbr", "locationname", "measureid", "data_value"], "cdc_places_raw")
        save_table(df, "bronze", "cdc_places_raw")
        return True
    except Exception as exc:
        print(f"[bronze/cdc_places] FAILED: {exc}")
        return False


def run_acs() -> bool:
    print("\n── ACS Demographics ──────────────────────────────────")
    if not config.CENSUS_API_KEY:
        print("[bronze/acs] SKIPPED: CENSUS_API_KEY not set. Add it to .env to enable.")
        return False
    try:
        df = ingest_acs()
        check_not_empty(df, "acs_demographics_raw")
        check_required_columns(df, ["county_fips", "B03002_001E", "B03002_012E"], "acs_demographics_raw")
        save_table(df, "bronze", "acs_demographics_raw")
        return True
    except Exception as exc:
        print(f"[bronze/acs] FAILED: {exc}")
        return False


def run_cdc_wonder() -> bool:
    print("\n── CDC Wonder Mortality ──────────────────────────────")
    try:
        df = ingest_cdc_wonder()
        # Empty is OK (no file found) — log but don't fail
        if len(df) == 0:
            save_table(df, "bronze", "cdc_wonder_mortality")
            return True
        check_required_columns(df, ["county", "race", "deaths"], "cdc_wonder_mortality")
        save_table(df, "bronze", "cdc_wonder_mortality")
        return True
    except Exception as exc:
        print(f"[bronze/cdc_wonder] FAILED: {exc}")
        return False


def run_chis() -> bool:
    print("\n── CHIS Prevalence ───────────────────────────────────")
    try:
        df = ingest_chis()
        check_not_empty(df, "chis_prevalence")
        check_required_columns(df, ["race_group", "age_group", "diabetes_prevalence"], "chis_prevalence")
        save_table(df, "bronze", "chis_prevalence")
        return True
    except Exception as exc:
        print(f"[bronze/chis] FAILED: {exc}")
        return False


def run_medicare() -> bool:
    print("\n── Medicare Beneficiary ──────────────────────────────")
    try:
        df = ingest_medicare()
        check_not_empty(df, "medicare_beneficiary")
        check_required_columns(df, ["county_fips", "total_beneficiaries"], "medicare_beneficiary")
        save_table(df, "bronze", "medicare_beneficiary")
        return True
    except Exception as exc:
        print(f"[bronze/medicare] FAILED: {exc}")
        return False


SOURCE_RUNNERS = {
    "cdc_places": run_cdc_places,
    "acs":        run_acs,
    "cdc_wonder": run_cdc_wonder,
    "chis":       run_chis,
    "medicare":   run_medicare,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Bronze ingestion pipeline")
    parser.add_argument(
        "--source",
        choices=list(SOURCE_RUNNERS),
        help="Run a single source only (default: all sources)",
    )
    args = parser.parse_args()

    print("══ Bronze Layer: Raw Data Ingestion ══════════════════")

    if args.source:
        sources = {args.source: SOURCE_RUNNERS[args.source]}
    else:
        sources = SOURCE_RUNNERS

    results: dict[str, bool] = {}
    for name, runner in sources.items():
        results[name] = runner()

    print("\n══ Bronze Summary ════════════════════════════════════")
    for name, ok in results.items():
        status = "✓" if ok else "✗"
        print(f"  {status}  {name}")

    failures = [n for n, ok in results.items() if not ok]
    if failures:
        print(f"\n  {len(failures)} source(s) failed: {failures}")
        # ACS failure (no API key) is expected in offline mode — don't exit 1
        non_key_failures = [f for f in failures if f != "acs"]
        if non_key_failures:
            sys.exit(1)
    else:
        print("\n  All sources ingested successfully.")


if __name__ == "__main__":
    main()
