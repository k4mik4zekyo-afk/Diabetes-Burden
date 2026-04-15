"""
Phase 3 tests — Gold analytical tables.
All tests use small in-memory DataFrames; no disk I/O required.
"""

from __future__ import annotations

import pandas as pd
import pytest

import config
from pipeline.gold.county_burden     import build_county_burden
from pipeline.gold.disparity_by_race import build_disparity_by_race
from pipeline.gold.intervention_roi  import build_intervention_roi


# ── Shared mini-fixtures ───────────────────────────────────────────────────────

@pytest.fixture()
def mini_places() -> pd.DataFrame:
    return pd.DataFrame([
        {"county_fips": "06001", "county_name": "Alameda", "diabetes_prev_age_adj": 9.5},
        {"county_fips": "06037", "county_name": "Los Angeles", "diabetes_prev_age_adj": 11.2},
    ])


@pytest.fixture()
def mini_acs() -> pd.DataFrame:
    return pd.DataFrame([
        {"county_fips": "06001", "total_population": 1_600_000,
         "pct_hispanic": 22.0, "pct_black": 11.0, "pct_white_nh": 40.0, "pct_asian": 18.0,
         "pct_poverty": 10.0, "pct_uninsured": 6.0},
        {"county_fips": "06037", "total_population": 10_000_000,
         "pct_hispanic": 48.0, "pct_black": 8.0, "pct_white_nh": 28.0, "pct_asian": 12.0,
         "pct_poverty": 15.0, "pct_uninsured": 9.0},
    ])


@pytest.fixture()
def mini_medicare() -> pd.DataFrame:
    return pd.DataFrame([
        {"county_fips": "06001", "total_beneficiaries": 200_000},
        {"county_fips": "06037", "total_beneficiaries": 1_000_000},
    ])


@pytest.fixture()
def mini_wonder() -> pd.DataFrame:
    return pd.DataFrame([
        {"county_fips": "06001", "race_group": "White NH",  "total_deaths": 200.0, "total_population": 640_000.0, "crude_rate_per_100k": 31.25, "est_ypll_per_100k": 312.5},
        {"county_fips": "06001", "race_group": "Hispanic",  "total_deaths": 100.0, "total_population": 352_000.0, "crude_rate_per_100k": 28.41, "est_ypll_per_100k": 284.1},
        {"county_fips": "06001", "race_group": "Black",     "total_deaths":  80.0, "total_population": 176_000.0, "crude_rate_per_100k": 45.45, "est_ypll_per_100k": 454.5},
        {"county_fips": "06037", "race_group": "White NH",  "total_deaths": 800.0, "total_population": 2_800_000.0, "crude_rate_per_100k": 28.57, "est_ypll_per_100k": 285.7},
        {"county_fips": "06037", "race_group": "Hispanic",  "total_deaths": 600.0, "total_population": 4_800_000.0, "crude_rate_per_100k": 12.50, "est_ypll_per_100k": 125.0},
        {"county_fips": "06037", "race_group": "Black",     "total_deaths": 200.0, "total_population":   800_000.0, "crude_rate_per_100k": 25.00, "est_ypll_per_100k": 250.0},
    ])


@pytest.fixture()
def mini_chis() -> pd.DataFrame:
    return pd.DataFrame([
        {"race_group": "White NH",  "age_group": "all", "diabetes_prevalence": 7.3,  "source": "NHIS_2022_PROXY", "year": 2022},
        {"race_group": "Hispanic",  "age_group": "all", "diabetes_prevalence": 12.2, "source": "NHIS_2022_PROXY", "year": 2022},
        {"race_group": "Black",     "age_group": "all", "diabetes_prevalence": 11.7, "source": "NHIS_2022_PROXY", "year": 2022},
        {"race_group": "Asian/PI",  "age_group": "all", "diabetes_prevalence": 9.4,  "source": "NHIS_2022_PROXY", "year": 2022},
        {"race_group": "AIAN",      "age_group": "all", "diabetes_prevalence": 14.8, "source": "NHIS_2022_PROXY", "year": 2022},
        {"race_group": "Other",     "age_group": "all", "diabetes_prevalence": 8.5,  "source": "NHIS_2022_PROXY", "year": 2022},
    ])


# ── county_burden tests ────────────────────────────────────────────────────────

class TestGoldCountyBurden:
    def test_row_count_matches_places(self, mini_places, mini_acs, mini_medicare, mini_wonder):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, mini_wonder)
        assert len(df) == len(mini_places)

    def test_required_columns_present(self, mini_places, mini_acs, mini_medicare, mini_wonder):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, mini_wonder)
        for col in ["county_fips", "county_name", "diabetes_prev_age_adj",
                    "est_diabetic_beneficiaries", "medicare_beneficiaries"]:
            assert col in df.columns, f"Missing column: {col}"

    def test_est_diabetic_beneficiaries_arithmetic(self, mini_places, mini_acs, mini_medicare, mini_wonder):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, mini_wonder)
        alameda = df[df["county_fips"] == "06001"].iloc[0]
        expected = round(200_000 * 9.5 / 100, 0)
        assert abs(float(alameda["est_diabetic_beneficiaries"]) - expected) < 1.0

    def test_ypll_total_computed_when_wonder_available(self, mini_places, mini_acs, mini_medicare, mini_wonder):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, mini_wonder)
        assert "ypll_per_100k_total" in df.columns
        # Alameda has wonder data
        alameda_ypll = df[df["county_fips"] == "06001"]["ypll_per_100k_total"].iloc[0]
        assert pd.notna(alameda_ypll)
        assert float(alameda_ypll) > 0

    def test_ypll_null_when_wonder_empty(self, mini_places, mini_acs, mini_medicare):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, pd.DataFrame())
        assert df["ypll_per_100k_total"].isna().all()

    def test_no_duplicate_fips(self, mini_places, mini_acs, mini_medicare, mini_wonder):
        df = build_county_burden(mini_places, mini_acs, mini_medicare, mini_wonder)
        assert df["county_fips"].nunique() == len(df)


# ── disparity_by_race tests ────────────────────────────────────────────────────

class TestGoldDisparityByRace:
    def test_six_race_groups(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        assert len(df) == len(config.RACE_GROUPS)

    def test_all_canonical_race_groups_present(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        for race in config.RACE_GROUPS:
            assert race in df["race_group"].values, f"Missing race group: {race}"

    def test_prevalence_filled_from_chis(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        hispanic = df[df["race_group"] == "Hispanic"].iloc[0]
        assert abs(float(hispanic["diabetes_prevalence"]) - 12.2) < 0.01

    def test_cost_per_person_positive(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        assert (df["est_annual_cost_per_person"] > 0).all()

    def test_cost_higher_for_higher_complication_rate(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        black_cost = float(df[df["race_group"] == "Black"]["est_annual_cost_per_person"].iloc[0])
        white_cost = float(df[df["race_group"] == "White NH"]["est_annual_cost_per_person"].iloc[0])
        # Black complication rate (0.44) > White NH (0.34) → higher cost
        assert black_cost > white_cost

    def test_total_medicare_cost_positive(self, mini_chis, mini_wonder, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, mini_wonder, mini_acs, mini_medicare)
        assert (df["est_total_medicare_cost"] > 0).all()

    def test_ypll_null_when_wonder_empty(self, mini_chis, mini_acs, mini_medicare):
        df = build_disparity_by_race(mini_chis, pd.DataFrame(), mini_acs, mini_medicare)
        assert df["ypll_per_100k"].isna().all()


# ── intervention_roi tests ─────────────────────────────────────────────────────

class TestGoldInterventionRoi:
    def _mini_disparity(self) -> pd.DataFrame:
        return pd.DataFrame([
            {"race_group": "White NH",  "diabetes_prevalence": 7.3,  "ypll_per_100k": 300.0, "avg_age_onset": 55.0, "est_annual_cost_per_person": 14620.0, "est_total_medicare_cost": 5e9},
            {"race_group": "Hispanic",  "diabetes_prevalence": 12.2, "ypll_per_100k": 400.0, "avg_age_onset": 47.0, "est_annual_cost_per_person": 15800.0, "est_total_medicare_cost": 8e9},
            {"race_group": "Black",     "diabetes_prevalence": 11.7, "ypll_per_100k": 450.0, "avg_age_onset": 46.0, "est_annual_cost_per_person": 16440.0, "est_total_medicare_cost": 4e9},
            {"race_group": "Asian/PI",  "diabetes_prevalence": 9.4,  "ypll_per_100k": 280.0, "avg_age_onset": 44.0, "est_annual_cost_per_person": 15080.0, "est_total_medicare_cost": 3e9},
            {"race_group": "AIAN",      "diabetes_prevalence": 14.8, "ypll_per_100k": 500.0, "avg_age_onset": 43.0, "est_annual_cost_per_person": 15540.0, "est_total_medicare_cost": 5e8},
            {"race_group": "Other",     "diabetes_prevalence": 8.5,  "ypll_per_100k": 320.0, "avg_age_onset": 50.0, "est_annual_cost_per_person": 15080.0, "est_total_medicare_cost": 2e9},
        ])

    def test_row_count(self):
        df = build_intervention_roi(self._mini_disparity())
        # 6 race groups × 3 scenarios = 18 rows
        assert len(df) == 18

    def test_three_scenarios_per_race(self):
        df = build_intervention_roi(self._mini_disparity())
        scenarios = df["intervention_scenario"].unique()
        assert len(scenarios) == 3

    def test_cost_savings_scale_with_scenario(self):
        """30% scenario should save 3× more than 10% scenario."""
        df = build_intervention_roi(self._mini_disparity())
        hisp_10 = float(df[(df["race_group"] == "Hispanic") & (df["intervention_scenario"] == "10pct_prevalence_reduction")]["cost_savings_estimate"].iloc[0])
        hisp_30 = float(df[(df["race_group"] == "Hispanic") & (df["intervention_scenario"] == "30pct_prevalence_reduction")]["cost_savings_estimate"].iloc[0])
        assert abs(hisp_30 / hisp_10 - 3.0) < 0.01

    def test_white_nh_excess_ypll_is_zero(self):
        df = build_intervention_roi(self._mini_disparity())
        white_row = df[(df["race_group"] == "White NH") & (df["intervention_scenario"] == "10pct_prevalence_reduction")].iloc[0]
        assert float(white_row["excess_ypll_vs_white"]) == 0.0

    def test_black_excess_ypll_positive(self):
        df = build_intervention_roi(self._mini_disparity())
        black_row = df[(df["race_group"] == "Black") & (df["intervention_scenario"] == "10pct_prevalence_reduction")].iloc[0]
        assert float(black_row["excess_ypll_vs_white"]) > 0

    def test_cost_savings_positive(self):
        df = build_intervention_roi(self._mini_disparity())
        assert (df["cost_savings_estimate"] > 0).all()
