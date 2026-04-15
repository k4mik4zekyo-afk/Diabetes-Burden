# Alameda County Diabetes Burden & Health Equity Analysis

An end-to-end epidemiological analysis of diabetes disease burden and cost disparities in Alameda County, California, stratified by race/ethnicity with statewide and Bay Area comparisons. Built as a portfolio project demonstrating applied epidemiology methodology on publicly available data using a medallion pipeline architecture.

**Research Question:** In Alameda County, do Latino and Black residents experience a disproportionate share of diabetes-related years of potential life lost (YPLL) compared to non-Hispanic White residents, and what is the estimated Medicare cost burden attributable to this disparity?

---

## Key Findings

| Metric | Alameda | California | Bay Area Comparison |
|---|---|---|---|
| Age-adjusted diabetes prevalence | **9.2%** | 10.6% | 3rd lowest in Bay Area |
| Hispanic YPLL per 100k | 385 | 410 | Below CA average |
| Hispanic YPLL vs. White NH | **+50% excess** | +60% excess | Smaller gap than CA |
| Medicare beneficiaries (est.) | **~825k** | — | Major share of CA cohort |
| Estimated diabetic beneficiaries | **~75,900** | — | Based on 9.2% prevalence |
| Total Medicare diabetes cost (est.) | **~$990 million/year** | ~$10.7 billion | 9.3% of CA total |
| Disparity-attributable excess cost | **~$24 million/year** | ~$310 million | Larger absolute burden |

See [`EPI_BRIEF.md`](EPI_BRIEF.md) for the full epidemiological brief.

---

## Project Structure

```
06 Diabetes Burden/
├── pipeline/
│   ├── bronze/          ← Raw ingestion (CDC PLACES, ACS, CDC Wonder, Medicare)
│   ├── silver/          ← Cleaning, standardization, FIPS joins
│   └── gold/            ← Analytical tables (Alameda focus + CA context)
├── analysis/
│   ├── descriptive.py   ← Alameda vs CA + national benchmark, race stratification
│   ├── ypll.py          ← YPLL per 100k by race; Alameda + Bay Area comparison
│   ├── cost_burden.py   ← Medicare cost estimates for Alameda with ADA 2022 benchmarks
│   └── intervention.py  ← Scenario models for Alameda: 10/20/30% prevalence reduction
├── viz/
│   ├── choropleth.py    ← Bay Area + CA prevalence map (Alameda highlighted)
│   ├── bar_charts.py    ← YPLL and cost burden (Alameda vs CA breakdown)
│   ├── scatter_plots.py ← Alameda ecological correlation scatter plots
│   └── scenario_table.py← Alameda intervention scenario bar chart + summary table
├── outputs/
│   ├── figures/         ← 7 chart exports (6 PNG + 1 HTML)
│   └── tables/          ← 9 CSV summaries (Alameda-focused)
├── data/
│   ├── raw/             ← Manual uploads (CDC Wonder TSV, CHIS if available)
│   ├── bronze/          ← Parquet: raw shape preserved
│   ├── silver/          ← Parquet: cleaned + standardized
│   └── gold/            ← Parquet: analytical layer
├── config.py            ← All paths, constants, epidemiological parameters (Alameda FIPS: 06001)
├── EPI_BRIEF.md         ← Epidemiological brief with Alameda quantified findings
└── CLAUDE.md            ← Project spec and implementation learnings
```

---

## Setup

### Prerequisites

- Python 3.10+
- A free Census API key from [api.census.gov/data/key_signup.html](https://api.census.gov/data/key_signup.html)

### Install

```bash
pip install -e ".[dev]"
```

### Configure

Create a `.env` file in the project root:

```
CENSUS_API_KEY=your_key_here
```

### CDC Wonder data (one-time manual step)

1. Go to [wonder.cdc.gov](https://wonder.cdc.gov) → Underlying Cause of Death
2. Filter: California counties, ICD-10 E10–E14, group by County + Race + Year, years 2018–2024
3. Export as tab-delimited `.txt`
4. Save to `data/raw/Underlying Cause of Death, 2018-2024, Single Race.tsv`

Without this file the pipeline runs successfully — YPLL columns will be null and logged as a warning.

---

## Running the Pipeline

```bash
# Full pipeline (bronze → silver → gold → analysis → viz)
make all

# Individual stages
make bronze     # Ingest: CDC PLACES, ACS, CDC Wonder, Medicare
make silver     # Clean + standardize + FIPS joins
make gold       # Build analytical gold tables
make analysis   # Compute descriptive stats, YPLL, cost burden, intervention scenarios
make viz        # Generate all 7 figures

# Clean and rebuild from scratch
make clean && make all
```

---

## Outputs

### Tables (`outputs/tables/`)

| File | Description |
|---|---|
| `descriptive_alameda_vs_ca_national.csv` | Alameda vs CA vs 9.4% national benchmark |
| `descriptive_race_stratified.csv` | Alameda: Prevalence, YPLL, cost by race group with disparity ratios |
| `descriptive_bay_area_comparison.csv` | Alameda vs 8 Bay Area counties |
| `ypll_alameda_by_race.csv` | YPLL per 100k by race in Alameda; excess vs. White NH baseline |
| `ypll_bay_area_comparison.csv` | YPLL ranking for Bay Area + select CA counties |
| `cost_burden_alameda_by_race.csv` | Alameda: Per-person and total Medicare cost by race group |
| `cost_burden_summary.csv` | Alameda total cost, disparity-attributable cost |
| `intervention_scenarios.csv` | 18 rows: 6 races × 3 scenarios (10/20/30% reduction) for Alameda |
| `intervention_scenarios_summary.csv` | Alameda-level totals per intervention scenario |
| `summary_for_portfolio.csv` | Consolidated single-table summary: Alameda key metrics with CA context |

### Figures (`outputs/figures/`)

| File | Description |
|---|---|
| `choropleth_bay_area_prevalence.html` | Interactive Bay Area + CA map — Alameda highlighted |
| `bar_ypll_alameda_by_race.png` | YPLL bars for Alameda by race; vs CA average lines |
| `bar_cost_burden_alameda_by_race.png` | Dual y-axis: Alameda per-person cost + total Medicare cost |
| `scatter_alameda_hispanic_vs_prevalence.png` | Alameda: % Hispanic vs. prevalence with Bay Area context |
| `scatter_alameda_poverty_vs_ypll.png` | Alameda: % poverty vs. YPLL with trend overlay |
| `bar_intervention_scenarios.png` | Grouped bars: Alameda cost savings by race × scenario |
| `table_intervention_summary.png` | Formatted table: Alameda totals by intervention scenario |

---

## Data Vintage & Timeline

| Component | Reference Year(s) | Rationale |
|---|---|---|
| **Prevalence** | 2022 | CDC PLACES (latest complete) + ACS 5-Year 2022; NHIS 2022 national proxy for race-stratified estimates |
| **Mortality (YPLL)** | 2018–2024 | CDC Wonder aggregated 7-year window to maximize non-suppressed counts at county × race level |
| **Demographics** | 2022 | ACS 5-Year 2022; used for FIPS joins, race proportions, poverty, insurance |
| **Cost benchmarks** | 2022 | American Diabetes Association. "Economic Costs of Diabetes in the United States in 2022." *Diabetes Care* 46, no. S1 (2023): S15–S43. Available at: https://professional.diabetes.org/sites/default/files/media/cost_of_diabetes_2022.pdf. Per-person costs: $13,000 (uncomplicated diabetes) and $26,000 (with complications) |
| **Medicare denominator** | ~2023–2024 | CMS Geographic Variation PUF (most recent public release); county beneficiary counts |

**Analysis reference date:** 2022 (cross-sectional snapshot). YPLL aggregates 2018–2024 to improve stability in rare strata.

---

## Data Inputs Gathered

| Source | Status | Location | Notes |
|---|---|---|---|
| **CDC PLACES 2022** | ✓ Ingested | `data/bronze/cdc_places_raw/` | Socrata API call (auto-pulled); ~4,640 rows all CA measures |
| **U.S. Census ACS 5-Year 2022** | ✓ Ingested | `data/bronze/acs_demographics_raw/` | Census API (requires key); race, poverty, insurance for all 58 CA counties |
| **CDC Wonder Mortality 2018–2024** | ⏳ Manual | `data/raw/Underlying Cause of Death, 2018-2024, Single Race.tsv` | Download from wonder.cdc.gov; ICD-10 E10–E14, grouped by County + Race + Year |
| **CDC NHIS 2022 (Race-stratified)** | ✓ Hardcoded | `config.py` | National estimates applied as CA proxy (CHIS unavailable); used for prevalence by race |
| **CMS Geographic Variation PUF** | ✓ Hardcoded | `config.py` | County-level Medicare beneficiary counts; all 58 CA counties embedded as fallback |
| **CHIS Race-stratified Prevalence** | ⏳ Optional | `data/raw/chis_prevalence/` | Would supersede NHIS if obtained; not yet available |
| **ADA Economic Costs 2022** | ✓ Hardcoded | `config.py` | Per-person cost by complication status ($13k uncomplicated, $26k+ complicated) |

**Legend:** ✓ = Available and in pipeline | ⏳ = Manual/optional input ready to accept

---

## Limitations

- **Medicare age restriction:** Cost analysis captures only beneficiaries 65+. Diabetes burden in working-age and younger populations (paid via Medicaid, commercial insurance, or uninsured) is not quantified. Disparities in younger age groups, where prevalence and complications are often highest, are not captured here.
- **YPLL calculation methodology:** YPLL per 100k is calculated as an **average annual rate** derived from 7-year aggregated mortality data (2018–2024). Deaths and population-years are summed across all 7 years, then converted to a per-100k rate and multiplied by 10 YPLL per death (based on average age at death ~65 years). The reported YPLL per 100k figure is therefore an annualized rate, not cumulative. A 7-year aggregation window was used to improve stability in rare strata (preventing CDC suppression of small counts), but this means YPLL estimates reflect longer-term patterns rather than a single-year snapshot.
- CDC Wonder suppresses death counts < 10. YPLL estimates for Alameda are more stable than smaller counties but should be interpreted with 95% CIs when available.
- NHIS 2022 national race estimates are applied to Alameda as a prevalence proxy (CHIS unavailable). Alameda's actual race-specific prevalence from CHIS would refine these estimates.
- **Temporal inconsistency across data sources:** CDC PLACES and ACS are 2022 snapshots, but CDC Wonder mortality data is aggregated across 2018–2024 (7-year window). This means YPLL estimates are based on longer-term mortality patterns while prevalence reflects a single year. A more temporally aligned analysis would either filter CDC Wonder to 2022 only or use multi-year prevalence estimates.
- **Prevalence data inconsistency in cost analysis:** CDC PLACES county-level diabetes prevalence is ingested for descriptive epidemiology, but Medicare cost estimates use NHIS national prevalence rates applied to CA instead. A more internally consistent approach would use the observed CDC PLACES prevalence data for cost estimation as well.
- Medicare cost estimates use published benchmarks with ecological race attribution (ACS proportions), not individual claims.
- Alameda-level correlations (e.g., % poverty vs. YPLL) are ecological and cannot establish individual-level causation.
- Intervention scenarios are proportional "what if" models — not causal estimates. Actual effect would depend on program uptake, fidelity, and underlying mechanisms.
- Bay Area comparison counties have varying demographic profiles; direct prevalence comparisons assume similar surveillance methodology across CDC PLACES estimates.
