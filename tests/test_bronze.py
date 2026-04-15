"""
Phase 1 tests — Bronze ingestion layer.
API calls are mocked; tests use fixture data from tests/fixtures/.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import config
from pipeline.bronze.cdc_places      import ingest_cdc_places
from pipeline.bronze.acs_demographics import ingest_acs, _fetch_census
from pipeline.bronze.cdc_wonder      import ingest_cdc_wonder, _parse_wonder_text
from pipeline.bronze.chis_prevalence import ingest_chis, _nhis_fallback
from pipeline.bronze.medicare        import ingest_medicare
from pipeline.storage                import save_table, load_table, table_exists
from pipeline.validation             import (
    DataValidationError,
    check_not_empty,
    check_required_columns,
    check_value_range,
)


# ── CDC PLACES ────────────────────────────────────────────────────────────────

class TestCdcPlaces:
    @pytest.mark.api
    def test_parses_api_response(self, fixtures_dir):
        """Mock the API and verify DataFrame shape and required columns."""
        sample = json.loads((fixtures_dir / "cdc_places_sample.json").read_text())
        mock_response = MagicMock()
        mock_response.json.return_value = sample
        mock_response.raise_for_status.return_value = None

        with patch("pipeline.bronze.cdc_places.requests.get", return_value=mock_response):
            df = ingest_cdc_places()

        assert len(df) == len(sample)
        assert "ingested_at" in df.columns
        assert "measureid" in df.columns
        assert "locationname" in df.columns
        assert all(df["stateabbr"] == "CA")

    @pytest.mark.api
    def test_paginates_on_full_page(self, fixtures_dir):
        """If a full page is returned, should make a second request."""
        sample = json.loads((fixtures_dir / "cdc_places_sample.json").read_text())
        # Simulate: first call returns PAGE_SIZE records, second returns empty
        from pipeline.bronze.cdc_places import PAGE_SIZE
        full_page = [sample[0]] * PAGE_SIZE
        mock_resp_1 = MagicMock()
        mock_resp_1.json.return_value = full_page
        mock_resp_1.raise_for_status.return_value = None

        mock_resp_2 = MagicMock()
        mock_resp_2.json.return_value = []
        mock_resp_2.raise_for_status.return_value = None

        with patch("pipeline.bronze.cdc_places.requests.get",
                   side_effect=[mock_resp_1, mock_resp_2]):
            df = ingest_cdc_places()

        assert len(df) == PAGE_SIZE

    @pytest.mark.api
    def test_ingested_at_column_present(self, fixtures_dir):
        sample = json.loads((fixtures_dir / "cdc_places_sample.json").read_text())
        mock_response = MagicMock()
        mock_response.json.return_value = sample
        mock_response.raise_for_status.return_value = None

        with patch("pipeline.bronze.cdc_places.requests.get", return_value=mock_response):
            df = ingest_cdc_places()

        assert df["ingested_at"].notna().all()


# ── ACS Demographics ──────────────────────────────────────────────────────────

class TestAcsDemographics:
    @pytest.mark.api
    def test_parses_census_response(self, fixtures_dir):
        """Mock both Census API calls and verify merged output."""
        acs_data = json.loads((fixtures_dir / "acs_sample.json").read_text())

        # Simulate Census API returns for detail and profile tables
        def make_mock(data):
            m = MagicMock()
            m.json.return_value = data
            m.raise_for_status.return_value = None
            return m

        with patch("pipeline.bronze.acs_demographics.requests.get",
                   side_effect=[make_mock(acs_data), make_mock(acs_data)]):
            df = ingest_acs(api_key="test_key")

        assert "county_fips" in df.columns
        assert "ingested_at" in df.columns
        assert df["county_fips"].str.startswith("06").all()

    def test_raises_on_missing_api_key(self):
        with pytest.raises(ValueError, match="CENSUS_API_KEY"):
            ingest_acs(api_key="")

    @pytest.mark.api
    def test_county_fips_format(self, fixtures_dir):
        acs_data = json.loads((fixtures_dir / "acs_sample.json").read_text())

        def make_mock(data):
            m = MagicMock()
            m.json.return_value = data
            m.raise_for_status.return_value = None
            return m

        with patch("pipeline.bronze.acs_demographics.requests.get",
                   side_effect=[make_mock(acs_data), make_mock(acs_data)]):
            df = ingest_acs(api_key="test_key")

        for fips in df["county_fips"]:
            assert len(fips) == 5, f"FIPS '{fips}' should be 5 characters"
            assert fips.isdigit(), f"FIPS '{fips}' should be all digits"


# ── CDC Wonder ────────────────────────────────────────────────────────────────

class TestCdcWonder:
    def test_parse_sample_file(self, fixtures_dir):
        """Parse the fixture .txt file and verify structure."""
        text = (fixtures_dir / "cdc_wonder_sample.txt").read_text()
        df = _parse_wonder_text(text)

        assert len(df) > 0
        assert "county" in df.columns
        assert "race" in df.columns
        assert "deaths" in df.columns

    def test_suppressed_cells_become_null(self, fixtures_dir):
        """Suppressed counts should be NaN, not the string 'Suppressed'."""
        text = (fixtures_dir / "cdc_wonder_sample.txt").read_text()
        df = _parse_wonder_text(text)

        # Verify no string "Suppressed" remains in numeric columns
        for col in ("deaths", "crude_rate"):
            assert df[col].dtype != object or df[col].isna().all(), (
                f"Column '{col}' should be numeric with NaN for suppressed values"
            )

    def test_missing_file_returns_empty_df(self, tmp_path):
        """If no .txt file in raw_dir, returns empty DataFrame, not an error."""
        df = ingest_cdc_wonder(raw_dir=tmp_path)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_metadata_rows_stripped(self, fixtures_dir):
        """Footer rows beginning with '---' should not appear in output."""
        text = (fixtures_dir / "cdc_wonder_sample.txt").read_text()
        df = _parse_wonder_text(text)

        if "county" in df.columns:
            assert not df["county"].str.startswith("---").any()

    def test_parse_real_file_from_raw_dir(self, fixtures_dir, tmp_path):
        """Copy the fixture file into a temp raw_dir and verify ingestion."""
        import shutil
        shutil.copy(fixtures_dir / "cdc_wonder_sample.txt", tmp_path / "wonder_data.txt")
        df = ingest_cdc_wonder(raw_dir=tmp_path)
        assert len(df) > 0


# ── CHIS Prevalence ───────────────────────────────────────────────────────────

class TestChisPrevalence:
    def test_nhis_fallback_has_all_race_groups(self):
        """NHIS fallback should include all canonical race groups."""
        df = _nhis_fallback()
        found_races = set(df["race_group"].unique())
        for race in config.NHIS_DIABETES_PREVALENCE:
            assert race in found_races, f"Race '{race}' missing from NHIS fallback"

    def test_nhis_fallback_prevalence_range(self):
        df = _nhis_fallback()
        check_value_range(df, "diabetes_prevalence", 0, 100, "nhis_fallback")

    def test_nhis_fallback_source_label(self):
        df = _nhis_fallback()
        assert (df["source"] == "NHIS_2022_PROXY").all()

    def test_loads_csv_if_present(self, tmp_path, fixtures_dir):
        """If a chis CSV exists in raw_dir, it should be loaded instead of fallback."""
        import shutil
        shutil.copy(fixtures_dir / "chis_sample.csv", tmp_path / "chis_2022.csv")
        df = ingest_chis(raw_dir=tmp_path)
        assert (df["source"] == "CHIS").all()

    def test_fallback_when_no_file(self, tmp_path):
        """When no CHIS file is present, fallback should run without error."""
        df = ingest_chis(raw_dir=tmp_path)
        assert len(df) > 0
        assert "ingested_at" in df.columns


# ── Medicare ──────────────────────────────────────────────────────────────────

class TestMedicare:
    def test_benchmark_has_58_counties(self):
        """The hardcoded benchmark should cover all 58 CA counties."""
        from pipeline.bronze.medicare import CMS_BENCHMARK
        assert len(CMS_BENCHMARK) == 58

    def test_benchmark_fips_match_config(self):
        """All benchmark FIPS codes should appear in config.CA_COUNTY_FIPS."""
        from pipeline.bronze.medicare import CMS_BENCHMARK
        for fips in CMS_BENCHMARK:
            assert fips in config.FIPS_TO_COUNTY, (
                f"FIPS {fips} in CMS_BENCHMARK not found in config.FIPS_TO_COUNTY"
            )

    def test_fallback_returns_58_rows(self, tmp_path):
        df = ingest_medicare(raw_dir=tmp_path)
        assert len(df) == 58

    def test_fallback_county_fips_format(self, tmp_path):
        df = ingest_medicare(raw_dir=tmp_path)
        for fips in df["county_fips"]:
            assert fips.startswith("06"), f"FIPS {fips} should start with 06"
            assert len(fips) == 5

    def test_loads_csv_if_present(self, fixtures_dir, tmp_path):
        """If a Medicare CSV is in raw_dir, it should be used."""
        import shutil
        shutil.copy(fixtures_dir / "medicare_sample.csv", tmp_path / "medicare_2022.csv")
        df = ingest_medicare(raw_dir=tmp_path)
        assert len(df) == 5  # fixture has 5 rows
        assert "county_fips" in df.columns

    def test_beneficiary_counts_positive(self, tmp_path):
        df = ingest_medicare(raw_dir=tmp_path)
        assert (df["total_beneficiaries"] > 0).all()


# ── Storage ───────────────────────────────────────────────────────────────────

class TestStorage:
    @pytest.mark.integration
    def test_save_and_load_roundtrip(self, tmp_data_dirs):
        """Save a DataFrame to bronze, reload it, verify it matches."""
        import pipeline.storage as storage
        original = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        storage.save_table(original, "bronze", "test_table")

        loaded = storage.load_table("bronze", "test_table")
        assert list(loaded["a"]) == [1, 2, 3]
        assert list(loaded["b"]) == ["x", "y", "z"]

    @pytest.mark.integration
    def test_table_exists_returns_false_before_save(self, tmp_data_dirs):
        import pipeline.storage as storage
        assert not storage.table_exists("bronze", "nonexistent")

    @pytest.mark.integration
    def test_table_exists_returns_true_after_save(self, tmp_data_dirs):
        import pipeline.storage as storage
        df = pd.DataFrame({"x": [1]})
        storage.save_table(df, "bronze", "exists_test")
        assert storage.table_exists("bronze", "exists_test")

    def test_load_raises_on_missing_table(self, tmp_data_dirs):
        import pipeline.storage as storage
        with pytest.raises(FileNotFoundError):
            storage.load_table("bronze", "does_not_exist")


# ── Validation ────────────────────────────────────────────────────────────────

class TestValidation:
    def test_check_not_empty_raises_on_empty(self):
        with pytest.raises(DataValidationError):
            check_not_empty(pd.DataFrame(), "test")

    def test_check_not_empty_passes_on_nonempty(self):
        check_not_empty(pd.DataFrame({"a": [1]}), "test")

    def test_check_required_columns_raises_on_missing(self):
        df = pd.DataFrame({"a": [1]})
        with pytest.raises(DataValidationError, match="Missing"):
            check_required_columns(df, ["a", "b"], "test")

    def test_check_required_columns_passes(self):
        df = pd.DataFrame({"a": [1], "b": [2]})
        check_required_columns(df, ["a", "b"], "test")

    def test_check_value_range_raises_on_out_of_range(self):
        df = pd.DataFrame({"val": [0.5, 1.5]})
        with pytest.raises(DataValidationError):
            check_value_range(df, "val", 0, 1, "test")

    def test_check_value_range_passes(self):
        df = pd.DataFrame({"val": [0.1, 0.5, 0.9]})
        check_value_range(df, "val", 0, 1, "test")

    def test_check_value_range_ignores_null_by_default(self):
        df = pd.DataFrame({"val": [0.5, None]})
        check_value_range(df, "val", 0, 1, "test")  # should not raise
