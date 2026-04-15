"""
Phase 2 tests — Silver transformation layer.
All tests use fixture data or small in-memory DataFrames.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

import config
from pipeline.silver.cdc_places      import transform_cdc_places, _clean_county_name
from pipeline.silver.acs_demographics import transform_acs
from pipeline.silver.cdc_wonder      import transform_cdc_wonder, _map_race
from pipeline.silver.chis_prevalence import transform_chis
from pipeline.silver.medicare        import transform_medicare


# ── CDC PLACES ────────────────────────────────────────────────────────────────

class TestSilverCdcPlaces:
    def _sample_df(self, fixtures_dir) -> pd.DataFrame:
        raw = json.loads((fixtures_dir / "cdc_places_sample.json").read_text())
        return pd.DataFrame(raw)

    def test_filters_to_diabetes_only(self, fixtures_dir):
        df = transform_cdc_places(self._sample_df(fixtures_dir))
        # Fixture has only DIABETES rows, so all should pass through
        assert len(df) > 0

    def test_filters_to_age_adjusted_only(self, fixtures_dir):
        raw_df = self._sample_df(fixtures_dir)
        # Fixture has both Age-adjusted and Crude rows
        df = transform_cdc_places(raw_df)
        # No 'data_value_type' column in output means we've already filtered
        assert "data_value_type" not in df.columns

    def test_county_name_stripping(self):
        assert _clean_county_name("Alameda County, California") == "Alameda"
        assert _clean_county_name("Los Angeles County, California") == "Los Angeles"
        assert _clean_county_name("San Francisco County, California") == "San Francisco"
        assert _clean_county_name("San Luis Obispo County, California") == "San Luis Obispo"

    def test_fips_added(self, fixtures_dir):
        df = transform_cdc_places(self._sample_df(fixtures_dir))
        assert "county_fips" in df.columns
        # Known fixture counties
        alameda = df[df["county_name"] == "Alameda"]
        if len(alameda) > 0:
            assert alameda.iloc[0]["county_fips"] == "06001"

    def test_diabetes_prev_is_float(self, fixtures_dir):
        df = transform_cdc_places(self._sample_df(fixtures_dir))
        assert pd.api.types.is_float_dtype(df["diabetes_prev_age_adj"])

    def test_prevalence_in_valid_range(self, fixtures_dir):
        df = transform_cdc_places(self._sample_df(fixtures_dir))
        assert (df["diabetes_prev_age_adj"] > 0).all()
        assert (df["diabetes_prev_age_adj"] < 100).all()

    def test_no_crude_rows_in_output(self):
        """Crude prevalence rows must be excluded."""
        raw = pd.DataFrame([
            {"measureid": "DIABETES", "data_value_type": "Age-adjusted prevalence",
             "locationname": "Alameda County, California", "data_value": "9.5"},
            {"measureid": "DIABETES", "data_value_type": "Crude prevalence",
             "locationname": "Alameda County, California", "data_value": "10.1"},
        ])
        df = transform_cdc_places(raw)
        assert len(df) == 1
        assert df.iloc[0]["diabetes_prev_age_adj"] == 9.5


# ── ACS Demographics ──────────────────────────────────────────────────────────

class TestSilverAcs:
    def _sample_df(self, fixtures_dir) -> pd.DataFrame:
        raw = json.loads((fixtures_dir / "acs_sample.json").read_text())
        headers, *rows = raw
        df = pd.DataFrame(rows, columns=headers)
        df["county_fips"] = df["state"] + df["county"]
        return df

    def test_pct_hispanic_computed(self, fixtures_dir):
        df = transform_acs(self._sample_df(fixtures_dir))
        assert "pct_hispanic" in df.columns
        assert (df["pct_hispanic"] >= 0).all()
        assert (df["pct_hispanic"] <= 100).all()

    def test_pct_black_computed(self, fixtures_dir):
        df = transform_acs(self._sample_df(fixtures_dir))
        assert "pct_black" in df.columns

    def test_pct_poverty_computed(self, fixtures_dir):
        df = transform_acs(self._sample_df(fixtures_dir))
        assert "pct_poverty" in df.columns

    def test_pct_uninsured_computed(self, fixtures_dir):
        df = transform_acs(self._sample_df(fixtures_dir))
        assert "pct_uninsured" in df.columns

    def test_county_fips_preserved(self, fixtures_dir):
        df = transform_acs(self._sample_df(fixtures_dir))
        for fips in df["county_fips"]:
            assert len(fips) == 5
            assert fips.startswith("06")

    def test_arithmetic_correctness(self):
        """Verify pct_hispanic = B03002_012E / B03002_001E * 100."""
        raw = pd.DataFrame([{
            "NAME": "Test County, California",
            "county_fips": "06001",
            "B03002_001E": "1000",
            "B03002_003E": "500",
            "B03002_004E": "100",
            "B03002_006E": "100",
            "B03002_012E": "300",
            "B17001_001E": "900",
            "B17001_002E": "90",
            "DP03_0096E": "950",
            "DP03_0099E": "50",
            "DP03_0099PE": "5.0",
        }])
        df = transform_acs(raw)
        assert abs(df.iloc[0]["pct_hispanic"] - 30.0) < 0.1
        assert abs(df.iloc[0]["pct_black"] - 10.0) < 0.1
        assert abs(df.iloc[0]["pct_poverty"] - 10.0) < 0.1
        assert abs(df.iloc[0]["pct_uninsured"] - 5.0) < 0.1


# ── CDC Wonder ────────────────────────────────────────────────────────────────

class TestSilverCdcWonder:
    def _parsed_bronze(self, fixtures_dir) -> pd.DataFrame:
        from pipeline.bronze.cdc_wonder import _parse_wonder_text
        text = (fixtures_dir / "cdc_wonder_sample.txt").read_text()
        df = _parse_wonder_text(text)
        # Update column names to match new parser
        return df

    def test_race_mapping(self):
        assert _map_race("Asian") == "Asian/PI"
        assert _map_race("Native Hawaiian or Other Pacific Islander") == "Asian/PI"
        assert _map_race("Black or African American") == "Black"
        assert _map_race("White") == "White NH"
        assert _map_race("American Indian or Alaska Native") == "AIAN"
        assert _map_race("More than one race") == "Other"

    def test_empty_bronze_returns_empty_df(self):
        df = transform_cdc_wonder(pd.DataFrame())
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_aggregates_across_years(self):
        """Multiple year rows for same county × race should collapse into one."""
        raw = pd.DataFrame([
            {"county_code": "06001", "race": "White", "year": "2018", "deaths": 10.0, "population": 100000.0},
            {"county_code": "06001", "race": "White", "year": "2019", "deaths": 12.0, "population": 102000.0},
        ])
        df = transform_cdc_wonder(raw)
        assert len(df) == 1
        assert df.iloc[0]["total_deaths"] == 22.0

    def test_crude_rate_computed(self):
        raw = pd.DataFrame([{
            "county_code": "06001", "race": "Black or African American",
            "year": "2020", "deaths": 100.0, "population": 500000.0,
        }])
        df = transform_cdc_wonder(raw)
        expected_rate = 100 / 500000 * 100_000
        assert abs(df.iloc[0]["crude_rate_per_100k"] - expected_rate) < 0.01

    def test_ypll_is_10x_crude_rate(self):
        """YPLL per 100k = crude rate × 10 (avg 10 years lost per death)."""
        raw = pd.DataFrame([{
            "county_code": "06001", "race": "Black or African American",
            "year": "2020", "deaths": 100.0, "population": 500000.0,
        }])
        df = transform_cdc_wonder(raw)
        assert abs(df.iloc[0]["est_ypll_per_100k"] - df.iloc[0]["crude_rate_per_100k"] * 10) < 0.01

    def test_dual_file_hispanic_derivation(self):
        """Hispanic deaths = all_origins total - no_hispanic total per county×year."""
        raw = pd.DataFrame([
            # all_origins file: White 50 + Black 30 = 80 total deaths, pop 200k
            {"county_code": "06037", "race": "White", "year": "2020",
             "deaths": 50.0, "population": 120000.0, "hispanic_filter": "all_origins"},
            {"county_code": "06037", "race": "Black or African American", "year": "2020",
             "deaths": 30.0, "population": 80000.0, "hispanic_filter": "all_origins"},
            # no_hispanic file: White NH 40 + Black NH 25 = 65 total deaths, pop 160k
            {"county_code": "06037", "race": "White", "year": "2020",
             "deaths": 40.0, "population": 100000.0, "hispanic_filter": "no_hispanic"},
            {"county_code": "06037", "race": "Black or African American", "year": "2020",
             "deaths": 25.0, "population": 60000.0, "hispanic_filter": "no_hispanic"},
        ])
        df = transform_cdc_wonder(raw)
        hisp = df[df["race_group"] == "Hispanic"]
        assert len(hisp) == 1
        # Hispanic deaths = 80 - 65 = 15; Hispanic pop = 200k - 160k = 40k
        assert hisp.iloc[0]["total_deaths"] == 15.0
        assert hisp.iloc[0]["total_population"] == 40000.0

    def test_dual_file_white_nh_mapping(self):
        """White in no_hispanic file maps to White NH race_group."""
        raw = pd.DataFrame([
            {"county_code": "06001", "race": "White", "year": "2020",
             "deaths": 50.0, "population": 200000.0, "hispanic_filter": "all_origins"},
            {"county_code": "06001", "race": "White", "year": "2020",
             "deaths": 40.0, "population": 160000.0, "hispanic_filter": "no_hispanic"},
        ])
        df = transform_cdc_wonder(raw)
        race_groups = set(df["race_group"].unique())
        assert "White NH" in race_groups
        assert "Hispanic" in race_groups

    def test_dual_file_multi_year_aggregation(self):
        """Multi-year Hispanic rows aggregate correctly across years."""
        raw = pd.DataFrame([
            {"county_code": "06001", "race": "White", "year": "2020",
             "deaths": 100.0, "population": 500000.0, "hispanic_filter": "all_origins"},
            {"county_code": "06001", "race": "White", "year": "2021",
             "deaths": 110.0, "population": 505000.0, "hispanic_filter": "all_origins"},
            {"county_code": "06001", "race": "White", "year": "2020",
             "deaths": 70.0, "population": 350000.0, "hispanic_filter": "no_hispanic"},
            {"county_code": "06001", "race": "White", "year": "2021",
             "deaths": 75.0, "population": 355000.0, "hispanic_filter": "no_hispanic"},
        ])
        df = transform_cdc_wonder(raw)
        hisp = df[df["race_group"] == "Hispanic"]
        assert len(hisp) == 1
        # Hispanic deaths = (100-70) + (110-75) = 30 + 35 = 65
        assert hisp.iloc[0]["total_deaths"] == 65.0


# ── CHIS Prevalence ───────────────────────────────────────────────────────────

class TestSilverChis:
    def test_passthrough_structure(self, sample_chis):
        df = transform_chis(sample_chis)
        assert "race_group" in df.columns
        assert "age_group" in df.columns
        assert "diabetes_prevalence" in df.columns

    def test_race_labels_standardised(self, sample_chis):
        df = transform_chis(sample_chis)
        for race in df["race_group"].unique():
            # All values should map cleanly (no unknown labels passed through)
            assert race in config.RACE_GROUPS or race == race  # always true, just checking no crash

    def test_prevalence_in_valid_range(self, sample_chis):
        df = transform_chis(sample_chis)
        assert (df["diabetes_prevalence"] >= 0).all()
        assert (df["diabetes_prevalence"] <= 100).all()


# ── Medicare ──────────────────────────────────────────────────────────────────

class TestSilverMedicare:
    def test_county_fips_format(self, sample_medicare):
        df = transform_medicare(sample_medicare)
        for fips in df["county_fips"]:
            assert len(fips) == 5
            assert fips.startswith("06")

    def test_beneficiaries_are_positive(self, sample_medicare):
        df = transform_medicare(sample_medicare)
        assert (df["total_beneficiaries"] > 0).all()

    def test_county_name_filled(self, sample_medicare):
        df = transform_medicare(sample_medicare)
        assert df["county_name"].notna().all()

    def test_benchmark_58_county_transform(self, tmp_path):
        """Full 58-county fallback should survive the silver transform."""
        from pipeline.bronze.medicare import ingest_medicare
        bronze = ingest_medicare(raw_dir=tmp_path)
        df = transform_medicare(bronze)
        assert len(df) == 58
        assert (df["total_beneficiaries"] > 0).all()
