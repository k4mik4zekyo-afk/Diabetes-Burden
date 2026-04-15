"""
Reusable data quality checks for all medallion layers.
Each function raises DataValidationError on failure, or logs a warning
for non-fatal issues (suppressed counts, expected nulls).
"""

from __future__ import annotations

import pandas as pd


class DataValidationError(Exception):
    """Raised when a critical data quality check fails."""


def check_not_empty(df: pd.DataFrame, name: str) -> None:
    if len(df) == 0:
        raise DataValidationError(f"[{name}] DataFrame is empty — expected rows")


def check_required_columns(df: pd.DataFrame, cols: list[str], name: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise DataValidationError(f"[{name}] Missing required columns: {missing}")


def check_no_duplicate_keys(df: pd.DataFrame, keys: list[str], name: str) -> None:
    n_dupes = df.duplicated(subset=keys).sum()
    if n_dupes > 0:
        raise DataValidationError(
            f"[{name}] {n_dupes} duplicate rows found on keys {keys}"
        )


def check_value_range(
    df: pd.DataFrame,
    col: str,
    min_val: float,
    max_val: float,
    name: str,
    allow_null: bool = True,
) -> None:
    series = df[col]
    if allow_null:
        series = series.dropna()
    out_of_range = series[(series < min_val) | (series > max_val)]
    if len(out_of_range) > 0:
        raise DataValidationError(
            f"[{name}] Column '{col}' has {len(out_of_range)} values "
            f"outside [{min_val}, {max_val}]: {out_of_range.head(5).tolist()}"
        )


def warn_null_count(df: pd.DataFrame, col: str, name: str) -> int:
    """Log the number of nulls in a column. Returns the count (non-fatal)."""
    n_nulls = df[col].isna().sum()
    if n_nulls > 0:
        print(f"[{name}] Warning: '{col}' has {n_nulls} null values ({n_nulls/len(df)*100:.1f}%)")
    return int(n_nulls)
