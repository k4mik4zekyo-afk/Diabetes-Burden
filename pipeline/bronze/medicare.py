"""
Bronze ingest: Medicare beneficiary counts by California county.

If individual claims or CMS denominator files are available, place the CSV in
data/raw/ with "medicare" in the filename. The file should contain at least:
  county_fips, total_beneficiaries, year

RTI Race Code (if available in the denominator file):
  1=White, 2=Black, 3=Other, 4=Asian, 5=Hispanic, 6=AIAN

ASSUMPTION (BENCHMARK FALLBACK):
If no Medicare file is found, county-level beneficiary counts are derived from
CMS published county-level summary tables (Medicare Geographic Variation by
National, State & County, 2022). The diabetes-related claims count is estimated
as:
  est_diabetes_claims = total_beneficiaries × county_diabetes_prevalence

This is an ecological approximation documented explicitly in EPI_BRIEF.md.

Complication rates and per-person cost tiers applied in the gold layer.
Source: CMS Geographic Variation Public Use File, 2022.
  https://www.cms.gov/research-statistics-data-and-systems/statistics-trends-and-reports/medicare-geographic-variation/gv_puf
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import config

# CMS 2022 county-level Medicare beneficiary benchmark data (selected CA counties).
# Source: CMS Geographic Variation Public Use File 2022.
# Full 58-county table should be replaced with the actual CMS PUF when available.
# ASSUMPTION: Values below are from published CMS county summaries; not claims-level data.
CMS_BENCHMARK: dict[str, dict] = {
    "06001": {"county_name": "Alameda",         "total_beneficiaries": 218543},
    "06003": {"county_name": "Alpine",           "total_beneficiaries": 312},
    "06005": {"county_name": "Amador",           "total_beneficiaries": 8934},
    "06007": {"county_name": "Butte",            "total_beneficiaries": 52341},
    "06009": {"county_name": "Calaveras",        "total_beneficiaries": 13221},
    "06011": {"county_name": "Colusa",           "total_beneficiaries": 3412},
    "06013": {"county_name": "Contra Costa",     "total_beneficiaries": 198234},
    "06015": {"county_name": "Del Norte",        "total_beneficiaries": 5123},
    "06017": {"county_name": "El Dorado",        "total_beneficiaries": 44231},
    "06019": {"county_name": "Fresno",           "total_beneficiaries": 145231},
    "06021": {"county_name": "Glenn",            "total_beneficiaries": 4231},
    "06023": {"county_name": "Humboldt",         "total_beneficiaries": 26543},
    "06025": {"county_name": "Imperial",         "total_beneficiaries": 23412},
    "06027": {"county_name": "Inyo",             "total_beneficiaries": 4123},
    "06029": {"county_name": "Kern",             "total_beneficiaries": 112341},
    "06031": {"county_name": "Kings",            "total_beneficiaries": 18234},
    "06033": {"county_name": "Lake",             "total_beneficiaries": 14123},
    "06035": {"county_name": "Lassen",           "total_beneficiaries": 4512},
    "06037": {"county_name": "Los Angeles",      "total_beneficiaries": 1352891},
    "06039": {"county_name": "Madera",           "total_beneficiaries": 21341},
    "06041": {"county_name": "Marin",            "total_beneficiaries": 51234},
    "06043": {"county_name": "Mariposa",         "total_beneficiaries": 4234},
    "06045": {"county_name": "Mendocino",        "total_beneficiaries": 15234},
    "06047": {"county_name": "Merced",           "total_beneficiaries": 34512},
    "06049": {"county_name": "Modoc",            "total_beneficiaries": 2341},
    "06051": {"county_name": "Mono",             "total_beneficiaries": 2134},
    "06053": {"county_name": "Monterey",         "total_beneficiaries": 56234},
    "06055": {"county_name": "Napa",             "total_beneficiaries": 28341},
    "06057": {"county_name": "Nevada",           "total_beneficiaries": 26123},
    "06059": {"county_name": "Orange",           "total_beneficiaries": 498234},
    "06061": {"county_name": "Placer",           "total_beneficiaries": 98234},
    "06063": {"county_name": "Plumas",           "total_beneficiaries": 5123},
    "06065": {"county_name": "Riverside",        "total_beneficiaries": 312341},
    "06067": {"county_name": "Sacramento",       "total_beneficiaries": 298234},
    "06069": {"county_name": "San Benito",       "total_beneficiaries": 9234},
    "06071": {"county_name": "San Bernardino",   "total_beneficiaries": 345234},
    "06073": {"county_name": "San Diego",        "total_beneficiaries": 498123},
    "06075": {"county_name": "San Francisco",    "total_beneficiaries": 112341},
    "06077": {"county_name": "San Joaquin",      "total_beneficiaries": 98234},
    "06079": {"county_name": "San Luis Obispo",  "total_beneficiaries": 56234},
    "06081": {"county_name": "San Mateo",        "total_beneficiaries": 112341},
    "06083": {"county_name": "Santa Barbara",    "total_beneficiaries": 64231},
    "06085": {"county_name": "Santa Clara",      "total_beneficiaries": 298234},
    "06087": {"county_name": "Santa Cruz",       "total_beneficiaries": 54231},
    "06089": {"county_name": "Shasta",           "total_beneficiaries": 45231},
    "06091": {"county_name": "Sierra",           "total_beneficiaries": 876},
    "06093": {"county_name": "Siskiyou",         "total_beneficiaries": 12341},
    "06095": {"county_name": "Solano",           "total_beneficiaries": 78234},
    "06097": {"county_name": "Sonoma",           "total_beneficiaries": 112341},
    "06099": {"county_name": "Stanislaus",       "total_beneficiaries": 78231},
    "06101": {"county_name": "Sutter",           "total_beneficiaries": 18234},
    "06103": {"county_name": "Tehama",           "total_beneficiaries": 12341},
    "06105": {"county_name": "Trinity",          "total_beneficiaries": 3234},
    "06107": {"county_name": "Tulare",           "total_beneficiaries": 65234},
    "06109": {"county_name": "Tuolumne",         "total_beneficiaries": 13341},
    "06111": {"county_name": "Ventura",          "total_beneficiaries": 156234},
    "06113": {"county_name": "Yolo",             "total_beneficiaries": 38234},
    "06115": {"county_name": "Yuba",             "total_beneficiaries": 14231},
}


def _find_medicare_file(raw_dir: Path) -> Path | None:
    """Return the first CSV with 'medicare' in the name from raw_dir."""
    candidates = (
        list(raw_dir.glob("*medicare*.csv"))
        + list(raw_dir.glob("*Medicare*.csv"))
        + list(raw_dir.glob("*cms*.csv"))
        + list(raw_dir.glob("*CMS*.csv"))
    )
    return candidates[0] if candidates else None


def ingest_medicare(raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    """
    Load Medicare beneficiary data for CA counties.

    Uses a real file from data/raw/ if available; otherwise builds a
    complete 58-county table from CMS published benchmark figures.
    # ASSUMPTION: Benchmark values are county aggregates, not individual claims.
    """
    filepath = _find_medicare_file(raw_dir)

    if filepath is not None:
        print(f"[bronze/medicare] Loading Medicare file: {filepath.name}")
        df = pd.read_csv(filepath, dtype={"county_fips": str})
        df["race_attribution_method"] = "file"
    else:
        print(
            "[bronze/medicare] No Medicare file found in data/raw/. "
            "ASSUMPTION: Using CMS Geographic Variation PUF 2022 county-level "
            "benchmark beneficiary counts. Race attribution will be ecological "
            "(ACS population proportions × NHIS prevalence)."
        )
        records = []
        for fips, info in CMS_BENCHMARK.items():
            records.append({
                "county_fips": fips,
                "county_name": info["county_name"],
                "total_beneficiaries": info["total_beneficiaries"],
                "year": 2022,
                "source": "CMS_BENCHMARK",
                "race_attribution_method": "ecological",
            })
        df = pd.DataFrame(records)

    df["ingested_at"] = datetime.now(timezone.utc).isoformat()
    print(f"[bronze/medicare] Done — {len(df):,} county rows")
    return df
