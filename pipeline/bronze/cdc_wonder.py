"""
Bronze ingest: CDC Wonder Underlying Cause of Death (diabetes, ICD-10 E10-E14).

CDC Wonder does not offer a public API, so data must be downloaded manually:
  1. Go to https://wonder.cdc.gov
  2. Select "Underlying Cause of Death"
  3. Filter: State = California, ICD-10 = E10-E14, Group by County + Race + Year
  4. Download as tab-delimited .txt file
  5. Place the file in data/raw/ (any .txt filename is accepted)

The raw file contains CDC metadata rows before and after the data table.
This module strips those rows, handles "Suppressed" cells (CDC suppresses
death counts < 10 to protect privacy), and returns a tidy DataFrame.

If no file is found in data/raw/, an empty DataFrame with the expected schema
is returned with a warning — downstream steps handle missing Wonder data
gracefully rather than crashing the entire pipeline.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import config

EXPECTED_COLS = ["county", "county_code", "race", "year", "deaths", "population", "crude_rate"]


def _find_wonder_files(raw_dir: Path) -> dict[str, Path | None]:
    """
    Detect the two CDC Wonder Single Race files in raw_dir:
      - all_origins: all persons, any Hispanic origin (filename does NOT contain "no hispanic")
      - no_hispanic: non-Hispanic persons only (filename contains "no hispanic", case-insensitive)

    Returns a dict with keys "all_origins" and "no_hispanic".
    """
    data_files = list(raw_dir.glob("*.txt")) + list(raw_dir.glob("*.tsv"))
    result: dict[str, Path | None] = {"all_origins": None, "no_hispanic": None}
    for f in data_files:
        if "no hispanic" in f.name.lower():
            result["no_hispanic"] = f
        else:
            result["all_origins"] = f
    return result


def _parse_wonder_text(text: str) -> pd.DataFrame:
    """
    Parse a CDC Wonder tab-delimited export string into a DataFrame.

    Reads the actual header row from the file and normalises column names,
    so the parser is robust to different CDC Wonder export configurations
    (with/without Year, with/without confidence intervals, etc.).

    Strips metadata rows (those starting with "---"),
    handles "Suppressed" cells by converting them to NaN.
    """
    lines = text.splitlines()

    # Data block ends at the first line starting with "---"
    data_lines = []
    for line in lines:
        stripped = line.strip().strip('"')
        if stripped.startswith("---") or stripped.startswith("Dataset:"):
            break
        data_lines.append(line)

    if not data_lines:
        return _empty_wonder_df()

    # Parse using the file's own header row
    content = "\n".join(data_lines)
    df = pd.read_csv(
        io.StringIO(content),
        sep="\t",
        dtype=str,
        keep_default_na=False,
    )

    # Normalise column names: lowercase, strip quotes, replace spaces with underscores
    df.columns = [
        c.strip().strip('"').lower().replace(" ", "_")
        for c in df.columns
    ]

    # Drop rows where county is blank (CDC Wonder sometimes emits total/subtotal rows)
    if "county" in df.columns:
        df = df[df["county"].str.strip().str.strip('"') != ""].copy()

    # Rename known column variants to canonical names
    rename_map = {
        "county":               "county",
        "county_code":          "county_code",
        "single_race_6":        "race",
        "race":                 "race",
        "hispanic_origin;_race":"race",
        "single_race_6_code":   "race_code",
        "year":                 "year",
        "year_code":            "year_code",
        "deaths":               "deaths",
        "population":           "population",
        "crude_rate":           "crude_rate",
        "notes":                "notes",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    # Replace "Suppressed" / "Unreliable" with NaN in numeric columns
    for col in ("deaths", "population", "crude_rate"):
        if col in df.columns:
            df[col] = df[col].replace({"Suppressed": pd.NA, "Unreliable": pd.NA, "Missing": pd.NA})
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Drop helper columns we don't need downstream
    df = df.drop(columns=["notes", "race_code", "year_code"], errors="ignore")

    df["ingested_at"] = datetime.now(timezone.utc).isoformat()
    return df


def _empty_wonder_df() -> pd.DataFrame:
    """Return an empty DataFrame with the expected Wonder schema."""
    return pd.DataFrame(columns=EXPECTED_COLS + ["ingested_at", "hispanic_filter"])





def ingest_cdc_wonder(raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    """
    Parse both CDC Wonder Single Race mortality files from data/raw/:
      - All-origins file: all persons, any Hispanic origin
      - No-Hispanic file: non-Hispanic persons only (filename contains "no hispanic")

    Adds a 'hispanic_filter' column tagged "all_origins" or "no_hispanic".
    The silver layer uses these tags to derive Hispanic deaths via subtraction.
    If no files are found, returns an empty DataFrame with the correct schema.
    """
    files = _find_wonder_files(raw_dir)

    if files["all_origins"] is None and files["no_hispanic"] is None:
        print(
            "[bronze/cdc_wonder] WARNING: No .txt/.tsv files found in data/raw/. "
            "Download CDC Wonder data and place files there to enable YPLL analysis. "
            "Returning empty DataFrame — downstream steps will handle gracefully."
        )
        return _empty_wonder_df()

    dfs = []
    for filter_tag, filepath in files.items():
        if filepath is None:
            continue
        print(f"[bronze/cdc_wonder] Parsing {filepath.name} ({filter_tag}) ...")
        text = filepath.read_text(encoding="utf-8", errors="replace")
        df = _parse_wonder_text(text)
        df["hispanic_filter"] = filter_tag
        dfs.append(df)

    result = pd.concat(dfs, ignore_index=True)

    n_suppressed = result[["deaths", "crude_rate"]].isna().any(axis=1).sum()
    print(
        f"[bronze/cdc_wonder] Done — {len(result):,} rows total, "
        f"{n_suppressed} rows with suppressed counts"
    )
    return result
