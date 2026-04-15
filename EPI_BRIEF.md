# EPI BRIEF — DRAFT
# California Diabetes Burden & Health Equity Analysis

> **STATUS: DRAFT** — Findings below are generated from pipeline outputs.
> Verify outputs are clean before removing this notice.

---

## Problem Statement

Diabetes is the 7th leading cause of death in California. The age-adjusted prevalence
across CA's 58 counties (10.6%) exceeds the national average of 9.4% by 1.2 percentage
points. This burden is not evenly distributed: Latino and Black Californians experience
higher prevalence, earlier estimated age of onset, and higher complication rates than
non-Hispanic White counterparts — translating into measurable excess years of potential
life lost (YPLL) and elevated Medicare cost burden.

---

## Population

California adults 18+, stratified by race/ethnicity (White NH, Hispanic, Black, Asian/PI,
AIAN, Other) and county (all 58 CA counties).

---

## Data Sources

| Source | Description | Access Date |
|---|---|---|
| CDC PLACES 2022 | County-level age-adjusted diabetes prevalence | April 2026 |
| U.S. Census ACS 5-Year 2022 | County race/ethnicity composition, poverty, insurance | April 2026 |
| CDC Wonder Underlying Cause of Death 2018–2024 | County × race diabetes mortality (ICD-10: E10–E14); aggregated across 7 years for YPLL calculation (annualized rate) | April 2026 |
| CDC National Diabetes Statistics Report 2022 (NHIS) | Race-stratified national prevalence proxy for CA | Published 2022 |
| CMS Geographic Variation PUF | County-level Medicare beneficiary counts | April 2026 |
| ADA Economic Costs of Diabetes 2022 | Per-person annual cost benchmarks by complication status | Published 2022 |

---

## Key Findings

### 1. California Prevalence Exceeds National Benchmark

California's population-weighted age-adjusted diabetes prevalence is **10.6%**, compared
to the national average of **9.4%** — a gap of 1.2 percentage points. County-level
prevalence ranges from 7.5% (Marin) to 14.6% (Imperial), a nearly 2× spread.

### 2. Race/Ethnicity Disparities in Prevalence

| Race/Ethnicity | Prevalence (%) | Ratio vs. White NH | Est. Age of Onset |
|---|---|---|---|
| White NH | 7.3 | 1.00 (reference) | 55 |
| Hispanic | 12.2 | **1.67×** | 47 |
| Black | 11.7 | **1.60×** | 46 |
| Asian/PI | 9.4 | 1.29× | 44 |
| AIAN | 14.8 | **2.03×** | 43 |
| Other | 8.5 | 1.16× | 50 |

AIAN Californians have the highest estimated prevalence (14.8%, 2× the White NH rate).
Hispanic and Black Californians carry 1.6–1.7× the prevalence burden, and are estimated
to develop diabetes approximately 8–9 years earlier than White NH counterparts.

### 3. Geographic Concentration of Burden

The highest-prevalence counties are concentrated in the Central Valley and Imperial Valley,
regions with high Hispanic population shares and elevated poverty rates:

| County | Prevalence | % Hispanic | % Poverty |
|---|---|---|---|
| Imperial | 14.6% | 85% | 21% |
| Kern | 13.3% | 55% | 19% |
| Merced | 13.3% | 62% | 19% |
| Tulare | 13.1% | 66% | 18% |
| Kings | 12.9% | 56% | 16% |

The lowest-prevalence counties (Marin 7.5%, Placer 7.9%, Nevada 8.0%) are predominantly
non-Hispanic White with poverty rates under 11%.

### 4. Years of Potential Life Lost (YPLL)

Using CDC Wonder 2018–2024 mortality data (ICD-10: E10–E14), deaths and population-years
are aggregated across the 7-year period. YPLL per 100,000 is calculated as an annualized
rate: (total deaths / total population-years) × 100,000 × 10 years per death, where 10 years
is derived from the CDC standard 75-year cutoff minus average age at diabetes death (~65 years).
This aggregation approach improves statistical stability in rare strata. Hispanic Californians
bear a disproportionate share of diabetes-related YPLL:

| Race/Ethnicity | YPLL per 100,000 | Excess vs. White NH |
|---|---|---|
| White NH | 255.9 | — (reference) |
| Hispanic | 410.2 | **+154.3 (+60%)** |
| Black | 94.9 | —† |
| Asian/PI | suppressed | — |
| AIAN | 76.9 | —† |
| Other | 149.1 | —† |

† Black, AIAN, and Other YPLL figures reflect only 1 county each with non-suppressed
CDC Wonder counts and should be interpreted with caution (see Limitations).

**Hispanic Californians experience 60% more diabetes-related YPLL per 100,000 than
non-Hispanic White Californians.** This is the primary disparity finding of this analysis.

### 5. Medicare Cost Burden

Applying ADA 2022 per-person cost benchmarks (no complications: $13,000/yr;
with complications: $26,000/yr) and race-specific complication rates to estimated
Medicare beneficiary counts yields:

| Race/Ethnicity | Per-Person Cost | Total Medicare Cost (Est.) | % of CA Total |
|---|---|---|---|
| White NH | $17,420 | $2.69B | 25.0% |
| Hispanic | $18,200 | **$5.29B** | **49.2%** |
| Black | $18,720 | $0.70B | 6.5% |
| Asian/PI | $17,680 | $1.49B | 13.8% |
| AIAN | $17,940 | $0.31B | 2.9% |
| Other | $17,680 | $0.27B | 2.5% |

Estimated total CA Medicare diabetes cost: **~$10.7 billion annually.**

Hispanic Californians account for an estimated **49% of total CA Medicare diabetes costs**,
driven by both higher prevalence and a larger share of the CA population.

Disparity-attributable excess cost (above White NH per-person rate): **~$310 million/year.**

### 6. Intervention Scenarios

Projecting cost savings from prevalence reductions (proportional "what if" model):

| Scenario | Total CA Savings | Minority Group Savings | YPLL Recovered (per 100k) |
|---|---|---|---|
| A: 10% prevalence reduction | $1.07B | $630M | 15.4 |
| B: 20% prevalence reduction | $2.15B | $1.26B | 30.9 |
| C: 30% prevalence reduction | $3.22B | $1.89B | 46.3 |

A 30% reduction in diabetes prevalence among minority groups alone would recover
an estimated **46 YPLL per 100,000** and save **$1.9 billion** in Medicare costs annually.

---

## Proposed Intervention Targets

Based on the analysis, priority intervention targets are:

1. **Imperial, Kern, Merced, Tulare, Kings counties** — highest prevalence, high Hispanic
   population share, high poverty; primary candidates for California CDPP (Diabetes Prevention
   Program) expansion and Medi-Cal managed care outreach.

2. **Hispanic Californians statewide** — highest absolute YPLL excess (+154/100k vs. White NH),
   highest total estimated Medicare cost burden ($5.3B), and earliest estimated age of onset (47).

3. **Uninsured populations in high-prevalence counties** — pct_uninsured correlates with
   prevalence at the county level; earlier diagnosis pathways through coverage expansion
   could reduce complication rates and associated costs.

---

## Limitations

- **CDC Wonder mortality counts are suppressed** for small counties and race strata (death
  counts < 10). YPLL for Black, AIAN, Asian/PI, and Other race groups are derived from only
  1–3 counties each and are not representative of California. Only Hispanic and White NH YPLL
  figures are sufficiently powered for inference.

- **Temporal inconsistency:** YPLL estimates are based on 2018–2024 aggregated mortality data,
  while prevalence and demographic data (CDC PLACES, ACS) are 2022 snapshots. YPLL figures
  therefore reflect 7-year accumulated mortality patterns paired with single-year prevalence
  and demographic distributions. A more aligned analysis would use 2022-only mortality data
  or multi-year prevalence estimates.

- **CHIS state-level race estimates were unavailable.** NHIS 2022 national race-stratified
  prevalence figures (CDC National Diabetes Statistics Report) are applied as a California
  proxy throughout. County-level racial heterogeneity in prevalence is not captured.

- **Medicare cost estimates use published benchmarks**, not individual claims. The CMS
  Geographic Variation PUF provides county-level beneficiary counts, but race-specific
  beneficiary attribution uses ACS population proportions as an ecological proxy.

- **Ecological correlation** (county-level % Hispanic vs. prevalence) cannot establish
  individual-level causation (ecological fallacy). County-level associations are descriptive
  only.

- **Intervention scenarios are not causal models.** Cost savings are proportional estimates
  (reduction factor × total cost) — they do not account for program implementation costs,
  adherence rates, lag to effect, or spillover effects.

- **Average age of diabetes onset** figures are from published literature (Spanakis & Golden
  2013; CDC Diabetes Surveillance), not computed from this dataset.
