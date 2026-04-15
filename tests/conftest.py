"""
Shared pytest fixtures.
The key fixture is `tmp_data_dirs`, which monkey-patches config paths so
pipeline tests write to a temp directory instead of the real data/ tree.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

import config


@pytest.fixture()
def tmp_data_dirs(tmp_path, monkeypatch):
    """
    Redirect all config data directories to a temporary location.
    Each test that touches the filesystem should request this fixture.
    """
    for attr, subdir in [
        ("DATA_DIR",   "data"),
        ("RAW_DIR",    "data/raw"),
        ("BRONZE_DIR", "data/bronze"),
        ("SILVER_DIR", "data/silver"),
        ("GOLD_DIR",   "data/gold"),
        ("OUTPUT_DIR", "outputs"),
        ("FIGURES_DIR","outputs/figures"),
        ("TABLES_DIR", "outputs/tables"),
    ]:
        path = tmp_path / subdir
        path.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(config, attr, path)

    # Also patch the storage module which imported the paths at load time
    import pipeline.storage as storage
    monkeypatch.setattr(storage, "config", config)

    return tmp_path


@pytest.fixture()
def fixtures_dir() -> Path:
    return Path(__file__).parent / "fixtures"


@pytest.fixture()
def sample_cdc_places(fixtures_dir) -> pd.DataFrame:
    path = fixtures_dir / "cdc_places_sample.json"
    return pd.DataFrame(json.loads(path.read_text()))


@pytest.fixture()
def sample_acs(fixtures_dir) -> pd.DataFrame:
    path = fixtures_dir / "acs_sample.json"
    data = json.loads(path.read_text())
    # Census API returns list of lists: first row is headers
    headers, *rows = data
    return pd.DataFrame(rows, columns=headers)


@pytest.fixture()
def sample_wonder(fixtures_dir) -> str:
    return (fixtures_dir / "cdc_wonder_sample.txt").read_text()


@pytest.fixture()
def sample_chis(fixtures_dir) -> pd.DataFrame:
    return pd.read_csv(fixtures_dir / "chis_sample.csv")


@pytest.fixture()
def sample_medicare(fixtures_dir) -> pd.DataFrame:
    return pd.read_csv(fixtures_dir / "medicare_sample.csv")
