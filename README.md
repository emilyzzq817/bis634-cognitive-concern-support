# BIS 634: Cognitive Concern to Support

This repository contains the data-processing pipeline for the project
**From Cognitive Concern to Support: Mapping Subjective Cognitive Decline and
Support Gaps in the United States**.

The current core uses the CDC *Alzheimer's Disease and Healthy Aging Data*
dataset (`hfr9-rurv`) and limits the extract to the `Cognitive Decline` class.

The [design document](docs/design_document.md) explains the data, cleaning,
analyses, display choices, limitations, and team contribution record. Its
screenshots are earlier local captures and need refreshing before final
submission; the [screenshot checklist](docs/screenshot_checklist.md) names the
interactions and captions needed for the final set.

## Important interpretation boundary

The source contains four cognitive-decline indicators:

- subjective cognitive decline or worsening memory loss;
- associated functional difficulty;
- need for assistance with day-to-day activities; and
- discussion with a health-care professional.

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
`python3 dashboard.py` locally and open `http://127.0.0.1:8050/dashboard/`.
The dashboard and API share one Flask server. Dash callbacks call the HTTP API
routes over loopback within the deployed service to fetch results; for deployment, use a threaded WSGI server (for
example `gunicorn --workers 1 --threads 4 'dashboard:server'`) so these
requests can be served concurrently. The explicit API exposes:

Full route, parameter, response, and error documentation is in
[`docs/api.md`](docs/api.md).

The repository also contains a `render.yaml` Blueprint for a single Render
web service. It installs `requirements.txt`, starts Gunicorn with four threads,
and exposes the dashboard at `/dashboard/` (with `/` redirecting there).

- `GET /api/schema`: cleaned-table fields, filter names, data types, and interpretation notes.
- `GET /api/data/cleaned`: filtered and paginated cleaned records. Optional filters:
  `state`, `year`, `period_type` (`annual` or `pooled`), `indicator`, `age`,
  `stratum_category`, `stratum`, and `estimate_status`. `limit` defaults to 100
  (maximum 500); `offset` defaults to 0. The response contains `parameters`,
  `data`, and `metadata` (`total_matching`, `returned`, `next_offset`,
  `source_file`). Invalid parameters return HTTP 400 with an `error` field.
- `GET /api/metadata/periods`: available annual and pooled periods with complete-profile counts.
- `GET /api/analysis/priority-index`: state ranking for one `period` (default
  `2019-2022` pooled). Optional weights `w_scd`, `w_function`, `w_assistance`,
  and `w_discussion` default to 1. Weights must be finite and nonnegative, with
  at least one positive. The response includes each state's component raw
  percentages, within-period percentile ranks, weighted score, rank, and
  coverage/interpretation metadata. Invalid parameters return HTTP 400.
- `GET /api/analysis/trend`: annual observations for required `state` and
  `indicator` (`scd_prevalence`, `functional_difficulty`, `needs_assistance`,
  `talked_to_professional`). Optional `start_year` and `end_year` default to
  2015 and 2022. The response includes observed estimates and CIs, absent or
  suppressed years, first-to-last percentage-point change, and an exploratory
  OLS slope only with at least three observations. Two observations are labeled
  `two_point_change`; fewer are `insufficient_data`. Invalid inputs return 400.
  Each observed point also includes the unweighted median of **other** states/DC
  with usable estimates for the same annual year and indicator, and the number
  of comparison states. Selecting a state on the Priority Index map or ranking,
  or finding it by state name or abbreviation in the searchable dropdown,
  opens its profile and a linked point chart with those same-year comparators.
- `GET /api/analysis/demographic-gap`: required `state`, `year`, `indicator`,
  and `group_by` (`age`, `sex`, or `race_ethnicity`). Compares available groups
  within the same annual state/year/indicator. The response includes each
  estimate and CI, pairwise percentage-point differences, and omitted groups
  with suppression/missingness reasons. Fewer than two available groups returns
  `insufficient_groups`, not a misleading zero difference. Invalid inputs
  return 400.

Example: `/api/data/cleaned?state=CT&year=2022&period_type=annual&indicator=scd_prevalence&limit=10`.
The API includes suppressed rows with null estimates and their original status
and footnote, so callers can distinguish them from zeros. Analysis endpoints
for all three analyses are present and used by the Dash interface.

Trend example: `/api/analysis/trend?state=CT&indicator=talked_to_professional&start_year=2015&end_year=2022`.
No missing years are interpolated, and 2019–2022 pooled estimates are excluded.

Demographic example: `/api/analysis/demographic-gap?state=CT&year=2022&indicator=talked_to_professional&group_by=sex`.
Race/ethnicity coverage is sparse, so only comparisons with at least two
published, analysis-ready estimates are shown. Percentage-point differences
alone do not establish statistical significance.

The priority index is a transparent comparison tool. Its four components have
different denominators, so each is converted to a 0–100 percentile rank among
states in the selected period before weighting. Pooled and annual estimates are
never combined in one ranking. The default pooled period offers broader state
coverage than a single annual year. Scores are not clinical risks or measures
of health-care quality. The dashboard reports how many states in the selected
top ten also appear in the equal-weight top ten, making weight sensitivity
visible. Analysis CSVs are cached in each server process after first use;
restart the service after replacing a processed data snapshot.

## Source

Centers for Disease Control and Prevention, *Alzheimer's Disease and Healthy
Aging Data*, Socrata dataset `hfr9-rurv`:
https://data.cdc.gov/Healthy-Aging/Alzheimer-s-Disease-and-Healthy-Aging-Data/hfr9-rurv

