"""
Bronze ingest: CDC PLACES county-level health data.

Source: CDC PLACES (Place-Level Chronic Disease and Health Outcomes),
Socrata API endpoint — no authentication required.
URL: https://data.cdc.gov/resource/swc5-untb.json

Filters to California at the API level to minimise data transfer.
All records for CA are ingested (all measures, not just diabetes) so that
downstream consumers can slice as needed without re-ingestion.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import requests

CDC_PLACES_URL = "https://data.cdc.gov/resource/swc5-untb.json"
PAGE_SIZE = 10_000


def ingest_cdc_places(url: str = CDC_PLACES_URL) -> pd.DataFrame:
    """
    Fetch all CDC PLACES records for California via paginated Socrata API.

    Returns a raw DataFrame preserving the API response shape, plus an
    `ingested_at` ISO-8601 timestamp column for reproducibility.
    """
    all_records: list[dict] = []
    offset = 0

    print(f"[bronze/cdc_places] Fetching from {url} ...")

    while True:
        params = {
            "$where": "stateabbr='CA'",
            "$limit": PAGE_SIZE,
            "$offset": offset,
        }
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        records: list[dict] = response.json()

        if not records:
            break

        all_records.extend(records)
        print(f"[bronze/cdc_places] Fetched {len(all_records):,} records so far ...")

        if len(records) < PAGE_SIZE:
            break

        offset += PAGE_SIZE

    df = pd.DataFrame(all_records)
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()

    print(f"[bronze/cdc_places] Done — {len(df):,} total rows")
    return df
