# BIS 634: Cognitive Concern to Support

This repository contains the data-processing pipeline for the project
**From Cognitive Concern to Support: Mapping Subjective Cognitive Decline and
Support Gaps in the United States**.

The current core uses the CDC *Alzheimer's Disease and Healthy Aging Data*
dataset (`hfr9-rurv`) and limits the extract to the `Cognitive Decline` class.

## Important interpretation boundary

The source contains four cognitive-decline indicators:

- subjective cognitive decline or worsening memory loss;
- associated functional difficulty;
- need for assistance with day-to-day activities; and
- discussion with a health-care professional.

It does **not** contain a separate published indicator for people who need help
but cannot obtain it. The pipeline therefore labels Q41 as `needs_assistance`,
not `unmet_assistance`.

The published table provides age, sex, and race/ethnicity strata but no
education stratum.

Subjective cognitive decline is a self-reported public-health measure. It is
not an Alzheimer's disease or dementia diagnosis.

## Directory layout

```text
data/raw/          Immutable CDC snapshots and metadata
data/processed/    Analysis-ready tables
data/reports/      Coverage, missingness, and QA reports
scripts/           Acquisition and processing scripts
tests/             Pipeline tests
```

## Reproduce the processing

```bash
python3 scripts/download_cdc_data.py --acquisition-date 2026-12-01
python3 scripts/process_cdc_cognitive_decline.py \
  --raw data/raw/cdc_cognitive_decline_2015_2022_2026-12-01.csv \
  --metadata data/raw/cdc_hfr9-rurv_metadata_2026-12-01.json
python3 -m unittest discover -s tests -v
```

The processing script never edits the raw files. It validates the schema and
question IDs, creates an explicit analytical key, separates annual from pooled
periods, preserves suppression reasons, and writes state-level and demographic
analysis tables.

## Primary outputs

- `cognitive_decline_clean_long.csv`: all source rows with normalized fields,
  quality flags, and consistently directed priority components.
- `state_overall_long.csv`: numeric overall estimates for the 50 states and DC.
- `state_overall_wide.csv`: one row per state-period with the four indicators,
  confidence limits, and a reversed health-care discussion gap.
- `demographic_long.csv`: numeric age, sex, and race/ethnicity estimates for
  subgroup analysis.
- `indicator_codebook.csv`: indicator definitions and denominator notes.
- `coverage_state_period.csv`: state-period coverage of the four indicators.
- `missingness_summary.csv`: missing/suppressed counts by indicator and stratum.
- `qa_report.md` and `qa_summary.json`: validation results and source manifest.

## API foundation

Install dependencies with `python3 -m pip install -r requirements.txt`, then run
`flask --app app run --debug` locally. The explicit API currently exposes:

- `GET /api/schema`: cleaned-table fields, filter names, data types, and interpretation notes.
- `GET /api/data/cleaned`: filtered and paginated cleaned records. Optional filters:
  `state`, `year`, `period_type` (`annual` or `pooled`), `indicator`, `age`,
  `stratum_category`, `stratum`, and `estimate_status`. `limit` defaults to 100
  (maximum 500); `offset` defaults to 0. The response contains `parameters`,
  `data`, and `metadata` (`total_matching`, `returned`, `next_offset`,
  `source_file`). Invalid parameters return HTTP 400 with an `error` field.

Example: `/api/data/cleaned?state=CT&year=2022&period_type=annual&indicator=scd_prevalence&limit=10`.
The API includes suppressed rows with null estimates and their original status
and footnote, so callers can distinguish them from zeros. Analysis endpoints
and the Dash interface are the next implementation stage.

## Source

Centers for Disease Control and Prevention, *Alzheimer's Disease and Healthy
Aging Data*, Socrata dataset `hfr9-rurv`:
https://data.cdc.gov/Healthy-Aging/Alzheimer-s-Disease-and-Healthy-Aging-Data/hfr9-rurv

