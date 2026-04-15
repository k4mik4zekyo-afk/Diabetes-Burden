"""
Medallion storage abstraction layer.
Reads and writes parquet files locally (bronze/silver/gold directories).
Swap this module for a Delta Lake implementation when running on Databricks.
"""

from __future__ import annotations

import pandas as pd
from pathlib import Path

import config


def _layer_dir(layer: str) -> Path:
    """Resolve the directory for a given medallion layer name."""
    mapping = {
        "bronze": config.BRONZE_DIR,
        "silver": config.SILVER_DIR,
        "gold":   config.GOLD_DIR,
    }
    if layer not in mapping:
        raise ValueError(f"Unknown layer '{layer}'. Must be one of: {list(mapping)}")
    return mapping[layer]


def save_table(df: pd.DataFrame, layer: str, name: str) -> Path:
    """
    Persist a DataFrame as a parquet file in the given medallion layer.
    Creates the layer directory if it does not exist.
    Returns the path where the file was written.
    """
    dir_path = _layer_dir(layer)
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / f"{name}.parquet"
    df.to_parquet(path, index=False)
    print(f"[storage] {layer}/{name}: saved {len(df):,} rows → {path}")
    return path


def load_table(layer: str, name: str) -> pd.DataFrame:
    """
    Load a parquet table from the given medallion layer.
    Raises FileNotFoundError if the table does not exist.
    """
    path = _layer_dir(layer) / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"Table '{layer}/{name}' not found at {path}. "
            f"Run 'make {layer}' first."
        )
    df = pd.read_parquet(path)
    print(f"[storage] {layer}/{name}: loaded {len(df):,} rows ← {path}")
    return df


def table_exists(layer: str, name: str) -> bool:
    """Return True if the parquet file for the given table exists."""
    return (_layer_dir(layer) / f"{name}.parquet").exists()
