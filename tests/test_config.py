"""Phase 0 — verify that config loads correctly and all paths resolve."""

import pytest
from pathlib import Path
import config


def test_project_root_exists():
    assert config.PROJECT_ROOT.exists()
    assert config.PROJECT_ROOT.is_dir()


def test_all_data_dirs_are_paths():
    for attr in ("DATA_DIR", "RAW_DIR", "BRONZE_DIR", "SILVER_DIR", "GOLD_DIR"):
        val = getattr(config, attr)
        assert isinstance(val, Path), f"{attr} should be a Path, got {type(val)}"


def test_output_dirs_are_paths():
    for attr in ("OUTPUT_DIR", "FIGURES_DIR", "TABLES_DIR"):
        val = getattr(config, attr)
        assert isinstance(val, Path), f"{attr} should be a Path, got {type(val)}"


def test_ca_county_fips_has_58_counties():
    assert len(config.CA_COUNTY_FIPS) == 58, (
        f"Expected 58 CA counties, got {len(config.CA_COUNTY_FIPS)}"
    )


def test_fips_format():
    for county, fips in config.CA_COUNTY_FIPS.items():
        assert fips.startswith("06"), f"{county}: FIPS should start with 06, got {fips}"
        assert len(fips) == 5, f"{county}: FIPS should be 5 digits, got '{fips}'"
        assert fips.isdigit(), f"{county}: FIPS should be all digits, got '{fips}'"


def test_reverse_fips_lookup():
    assert len(config.FIPS_TO_COUNTY) == 58
    # spot check
    assert config.FIPS_TO_COUNTY["06037"] == "Los Angeles"
    assert config.FIPS_TO_COUNTY["06075"] == "San Francisco"


def test_epidemiological_constants():
    assert config.YPLL_CUTOFF_AGE == 75
    assert config.COST_NO_COMPLICATIONS == 13_000
    assert config.COST_WITH_COMPLICATIONS == 26_000
    assert 0 < config.NATIONAL_DIABETES_PREVALENCE < 100


def test_complication_rates_by_race():
    for race, rate in config.COMPLICATION_RATES.items():
        assert 0 < rate < 1, f"{race}: complication rate should be between 0 and 1"


def test_nhis_prevalence_by_race():
    for race, prev in config.NHIS_DIABETES_PREVALENCE.items():
        assert 0 < prev < 100, f"{race}: prevalence should be a percentage in (0, 100)"
