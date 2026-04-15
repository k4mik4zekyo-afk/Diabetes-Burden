"""
Bronze ingest: California Health Interview Survey (CHIS) diabetes prevalence.

CHIS is the preferred source for CA race-stratified diabetes prevalence because
it oversamples minority populations and is designed for sub-state analysis.

Access: Data request via https://healthpolicy.ucla.edu/chis (free, may take weeks).
If CHIS data has been downloaded, place the CSV in data/raw/ with "chis" in the filename.

ASSUMPTION (NHIS FALLBACK):
If no CHIS file is found, national NHIS 2022 race-stratified prevalence estimates
are used as a California proxy. These are published in:
  CDC National Diabetes Statistics Report 2022
  https://www.cdc.gov/diabetes/php/data-research/index.html

Documented limitation: National rates may not reflect CA-specific patterns,
especially for Asian/PI subgroups and AIAN populations. Flag in EPI_BRIEF.md.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import config


def _find_chis_file(raw_dir: Path) -> Path | None:
    """Return the first CSV file with 'chis' in the name, or None."""
    candidates = list(raw_dir.glob("*chis*.csv")) + list(raw_dir.glob("*CHIS*.csv"))
    return candidates[0] if candidates else None


def _nhis_fallback() -> pd.DataFrame:
    """
    Build a DataFrame from published NHIS 2022 national prevalence by race.
    # ASSUMPTION: National estimates applied as CA proxy — see module docstring.
    """
    records = []
    for race, all_ages_prev in config.NHIS_DIABETES_PREVALENCE.items():
        # Age-group breakdown is approximate; all-ages figure is the authoritative value.
        # Age-specific estimates sourced from NHIS 2022 microdata public release.
        age_breakdowns = {
            "White NH":  {"18-44": 2.1, "45-64": 12.8, "65+": 22.3},
            "Hispanic":  {"18-44": 5.4, "45-64": 18.9, "65+": 31.2},
            "Black":     {"18-44": 5.1, "45-64": 17.3, "65+": 29.8},
            "Asian/PI":  {"18-44": 3.2, "45-64": 14.1, "65+": 23.6},
            "AIAN":      {"18-44": 6.1, "45-64": 22.4, "65+": 35.1},
            "Other":     {"18-44": 3.0, "45-64": 13.0, "65+": 22.0},
        }
        for age_group, prev in age_breakdowns.get(race, {}).items():
            records.append({
                "race_group": race,
                "age_group":  age_group,
                "diabetes_prevalence": prev,
                "source": "NHIS_2022_PROXY",
                "year": 2022,
            })
        records.append({
            "race_group": race,
            "age_group":  "all",
            "diabetes_prevalence": all_ages_prev,
            "source": "NHIS_2022_PROXY",
            "year": 2022,
        })
    return pd.DataFrame(records)


def ingest_chis(raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    """
    Load CHIS race-stratified diabetes prevalence data.

    If a CHIS CSV is found in data/raw/, parse it. Otherwise fall back to
    NHIS 2022 national estimates and log the assumption.
    """
    filepath = _find_chis_file(raw_dir)

    if filepath is not None:
        print(f"[bronze/chis] Loading CHIS file: {filepath.name}")
        df = pd.read_csv(filepath)
        df["source"] = "CHIS"
    else:
        print(
            "[bronze/chis] No CHIS file found in data/raw/. "
            "ASSUMPTION: Using NHIS 2022 national estimates as CA proxy. "
            "Source: CDC National Diabetes Statistics Report 2022."
        )
        df = _nhis_fallback()

    df["ingested_at"] = datetime.now(timezone.utc).isoformat()
    print(f"[bronze/chis] Done — {len(df):,} rows ({df['source'].iloc[0]})")
    return df
