# CDC Cognitive Decline Dataset Processing

## Completed pipeline

The repository now includes a reproducible acquisition and cleaning pipeline
for CDC Socrata dataset `hfr9-rurv`, limited to the `Cognitive Decline` class.

The saved raw snapshot contains 22,182 rows and 31 columns. Processing produced:

- a normalized long table containing all source records;
- an overall state/DC long table;
- a state-period wide table for mapping and priority-index analysis;
- a demographic long table for subgroup analysis;
- an indicator codebook;
- state-period coverage and missingness reports; and
- machine-readable and Markdown QA reports.

## Validation results

- Analytical-key duplicates: 0
- Invalid confidence intervals: 0
- Estimates outside 0–100: 0
- Numeric estimates: 14,136
- Analysis-ready estimates with confidence intervals: 14,039
- Missing or suppressed estimates: 8,046
- Overall state/DC records: 820
- Complete state-period profiles: 205
- Analysis-ready demographic records: 9,003
- States/DC with at least three annual observations: 29 of 51

## Indicator findings

The CDC table contains four Cognitive Decline questions:

1. Q30: subjective cognitive decline or worsening memory loss;
2. Q31: associated functional difficulty;
3. Q41: need for assistance with day-to-day activities; and
4. Q42: discussion with a health-care professional.

The table does not publish a separate measure of needing help but being unable
to obtain it. Q41 must therefore be described as `needs_assistance`, not
`unmet_assistance`.

The published table also does not contain education as a demographic
stratification. Available subgroup dimensions are age plus sex or
race/ethnicity.

## Required analytical rules

- Use the generated `analysis_key`; source `rowid` is not unique.
- Keep annual estimates separate from pooled 2019–2022 estimates.
- Fit annual trends only for the 29 jurisdictions with at least three annual observations; report two-point comparisons as change, not trend.
- Never convert suppressed or unavailable estimates to zero.
- Reverse Q42 as `100 - talked_to_professional_pct` only when constructing a
  discussion-gap component.
- Standardize components before building an index because their denominators
  differ.
- Treat SCD as a self-reported public-health indicator, not a diagnosis.

## Source

Centers for Disease Control and Prevention, *Alzheimer's Disease and Healthy
Aging Data*, dataset `hfr9-rurv`, public-domain data.

https://data.cdc.gov/Healthy-Aging/Alzheimer-s-Disease-and-Healthy-Aging-Data/hfr9-rurv

