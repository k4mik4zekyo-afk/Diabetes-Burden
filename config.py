"""
Central configuration for the CA Diabetes Burden project.
All paths, API endpoints, and epidemiological constants live here.
Load a .env file first so CENSUS_API_KEY is available from the environment.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ── Paths ─────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data"))

RAW_DIR    = DATA_DIR / "raw"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR   = DATA_DIR / "gold"

OUTPUT_DIR  = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR  = OUTPUT_DIR / "tables"

# Create directories on import so every module can rely on them existing
for _d in (RAW_DIR, BRONZE_DIR, SILVER_DIR, GOLD_DIR, FIGURES_DIR, TABLES_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ── API configuration ─────────────────────────────────────────────────────────

CENSUS_API_KEY = os.getenv("CENSUS_API_KEY", "")
ACS_YEAR = 2022
CDC_PLACES_URL = "https://data.cdc.gov/resource/swc5-untb.json"
CENSUS_BASE_URL = f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5"

# ── California County FIPS lookup ─────────────────────────────────────────────
# Canonical mapping: clean county name → 5-digit FIPS code
# All 58 California counties (FIPS series 06001–06115, odd numbers only)

CA_COUNTY_FIPS: dict[str, str] = {
    "Alameda":         "06001",
    "Alpine":          "06003",
    "Amador":          "06005",
    "Butte":           "06007",
    "Calaveras":       "06009",
    "Colusa":          "06011",
    "Contra Costa":    "06013",
    "Del Norte":       "06015",
    "El Dorado":       "06017",
    "Fresno":          "06019",
    "Glenn":           "06021",
    "Humboldt":        "06023",
    "Imperial":        "06025",
    "Inyo":            "06027",
    "Kern":            "06029",
    "Kings":           "06031",
    "Lake":            "06033",
    "Lassen":          "06035",
    "Los Angeles":     "06037",
    "Madera":          "06039",
    "Marin":           "06041",
    "Mariposa":        "06043",
    "Mendocino":       "06045",
    "Merced":          "06047",
    "Modoc":           "06049",
    "Mono":            "06051",
    "Monterey":        "06053",
    "Napa":            "06055",
    "Nevada":          "06057",
    "Orange":          "06059",
    "Placer":          "06061",
    "Plumas":          "06063",
    "Riverside":       "06065",
    "Sacramento":      "06067",
    "San Benito":      "06069",
    "San Bernardino":  "06071",
    "San Diego":       "06073",
    "San Francisco":   "06075",
    "San Joaquin":     "06077",
    "San Luis Obispo": "06079",
    "San Mateo":       "06081",
    "Santa Barbara":   "06083",
    "Santa Clara":     "06085",
    "Santa Cruz":      "06087",
    "Shasta":          "06089",
    "Sierra":          "06091",
    "Siskiyou":        "06093",
    "Solano":          "06095",
    "Sonoma":          "06097",
    "Stanislaus":      "06099",
    "Sutter":          "06101",
    "Tehama":          "06103",
    "Trinity":         "06105",
    "Tulare":          "06107",
    "Tuolumne":        "06109",
    "Ventura":         "06111",
    "Yolo":            "06113",
    "Yuba":            "06115",
}

# Reverse lookup: FIPS → county name
FIPS_TO_COUNTY: dict[str, str] = {v: k for k, v in CA_COUNTY_FIPS.items()}

# ── Race/ethnicity labels ─────────────────────────────────────────────────────
# Canonical labels used across all pipeline layers.
# Maps various source-specific codes → standard label.

RACE_GROUPS = ["White NH", "Hispanic", "Black", "Asian/PI", "AIAN", "Other"]

WONDER_RACE_MAP: dict[str, str] = {
    "White": "White NH",
    "Non-Hispanic White": "White NH",
    "Hispanic or Latino": "Hispanic",
    "Black or African American": "Black",
    "Asian or Pacific Islander": "Asian/PI",
    "American Indian or Alaska Native": "AIAN",
    "More than one race": "Other",
    "Other": "Other",
}

# ── Epidemiological constants ─────────────────────────────────────────────────

YPLL_CUTOFF_AGE = 75  # CDC standard cutoff for YPLL calculation

# ADA 2022 Economic Costs of Diabetes in the U.S.
# Source: American Diabetes Association. "Economic Costs of Diabetes in the United States in 2022."
# Diabetes Care 46, no. S1 (2023): S15–S43.
# https://professional.diabetes.org/sites/default/files/media/cost_of_diabetes_2022.pdf
COST_NO_COMPLICATIONS    = 13_000   # USD per person per year (uncomplicated diabetes)
COST_WITH_COMPLICATIONS  = 26_000   # USD per person per year (with complications)

# Complication rate by race — proportion with ≥1 complication at diagnosis.
# Sources: ADA 2022 Economic Report; Cowie et al. 2019 NHIS analysis.
COMPLICATION_RATES: dict[str, float] = {
    "White NH":  0.34,
    "Hispanic":  0.40,
    "Black":     0.44,
    "Asian/PI":  0.36,
    "AIAN":      0.38,
    "Other":     0.36,
}

# NHIS 2022 national race-stratified diabetes prevalence (age-adjusted %).
# ASSUMPTION: applied as CA proxy when CHIS state-level data is unavailable.
# Source: CDC National Diabetes Statistics Report 2022.
NHIS_DIABETES_PREVALENCE: dict[str, float] = {
    "White NH":  7.3,
    "Hispanic":  12.2,
    "Black":     11.7,
    "Asian/PI":  9.4,
    "AIAN":      14.8,
    "Other":     8.5,
}

# National benchmark for CA comparison
NATIONAL_DIABETES_PREVALENCE = 9.4  # CDC 2022, adults 18+
