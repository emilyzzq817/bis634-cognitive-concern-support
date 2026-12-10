# BIS 634 API reference

Base URL: the dashboard's origin. Locally this is `http://127.0.0.1:8050`.
All routes below use `GET` and return JSON. Invalid query parameters return
HTTP 400 with an `error` string. The dashboard calls these same routes over
HTTP; they can also be used without opening the dashboard.

## Data and metadata

### `GET /api/schema`

Returns the cleaned long table's column names, numeric and Boolean fields,
accepted filter names, and interpretation notes. No parameters.

### `GET /api/metadata/periods`

Returns annual period labels and the number of complete state
profiles in each period. No parameters.

### `GET /api/metadata/pipeline`

Returns the saved QA manifest: source snapshot name, raw and clean row counts,
estimate availability, duplicate checks, years, and interpretation notes.
No parameters.

### `GET /api/data/cleaned`

Returns a subset of the cleaned long table. Filters are optional: `state`
(two-letter abbreviation), `year` (four-digit start year), `period_type`
(`annual` or `pooled`), `indicator`, `age`, `stratum_category`, `stratum`,
and `estimate_status`. `limit` defaults to 100 and must be 1–500; `offset`
defaults to 0 and must be nonnegative.

Example: `/api/data/cleaned?state=CT&year=2022&period_type=annual&indicator=scd_prevalence&limit=10`

Response: `parameters` contains the applied query; `data` is an array of
cleaned records; `metadata` contains `total_matching`, `returned`,
`next_offset`, and `source_file`. Numeric blanks are JSON `null`. A missing
or suppressed estimate is distinguishable through `estimate_status` and
`data_value_footnote`.

## Analyses

### `GET /api/analysis/priority-index`

Optional `period` defaults to `2019`. Only four-digit years from 2015 through 2022 are accepted. Other values return HTTP 400.

The index uses single survey years only. CDC rows labeled 2019–2022 are excluded: for 38 of 48 states they are identical to that state's most recent single year, and CDC does not document how they were produced. The default year is 2019, which has complete four-indicator profiles for 32 states (second only to 2015 with 34) and is the last survey year before COVID-19 disrupted BRFSS data collection in 2020. Users can select any year from 2015 to 2022.

Pooled records remain available through `/api/data/cleaned?period_type=pooled`.

Optional weights `w_scd`, `w_function`,
`w_assistance`, and `w_discussion` default to 1. Each must be a finite
nonnegative number, and at least one must be positive.

Example: `/api/analysis/priority-index?period=2019&w_scd=2&w_function=1&w_assistance=1&w_discussion=1`

Response: `data` contains state code/name, `rank`, weighted `score`,
`component_percentiles`, and `component_percentages`. `metadata` contains
period type, included/excluded profile counts, normalization, and cautions.
`excluded_periods` lists `["2019-2022"]`. `states_without_data` lists abbreviations of states or DC lacking a complete profile, including jurisdictions with no published profile for the selected year.
Each component is converted to a 0–100 percentile rank within one period
before weighting. This is an exploratory prioritization index, not a
validated clinical risk score.

### `GET /api/analysis/trend`

Required `state` and `indicator`. Valid indicators: `scd_prevalence`,
`functional_difficulty`, `needs_assistance`, and `talked_to_professional`.
Optional `start_year` and `end_year` default to 2015 and 2022 and must be
within that range in ascending order.

Example: `/api/analysis/trend?state=CT&indicator=scd_prevalence&start_year=2015&end_year=2022`

Response: `data` lists each observed annual point with estimate and confidence
limits. `analysis` gives `classification`, first-to-last percentage-point
change (or `null`), and slope in percentage points per year (or `null`).
`metadata` lists observations used and each missing year with its reason.
Three or more observations yield an exploratory OLS slope; two yield only
change; fewer yield `insufficient_data`. Pooled estimates are excluded and
missing years are not interpolated.

### `GET /api/analysis/trend-multi`

Request multiple annual trends from one cleaned-data snapshot. Pass `states` as a comma-separated list of abbreviations (including DC or US), or use `all` for all 52 locations. The indicator and year bounds follow the single-location trend endpoint. Invalid codes return HTTP 400 with all offending codes in the error message.

Example: `/api/analysis/trend-multi?states=CT,TX,US&indicator=scd_prevalence&start_year=2015&end_year=2022`.

The response includes the normalized selection in `parameters.states`, a single-location trend result per code in `data`, and `metadata.locations_requested`. Each US observation includes `states_reporting`, the number of states and DC with an analysis-ready overall estimate for that year and indicator.

### `GET /api/analysis/demographic-gap`

Required `state`, `year`, `indicator`, and `group_by`. `group_by` is `age`,
`sex`, or `race_ethnicity`. `year` must be an annual year from 2015–2022.
The indicator choices are the same as for `/api/analysis/trend`.

Example: `/api/analysis/demographic-gap?state=CT&year=2022&indicator=scd_prevalence&group_by=sex`

Response: `data` contains each available group's point estimate and
confidence limits; `comparisons` contains signed and absolute pairwise
percentage-point differences. `metadata` lists the expected and available
groups, omitted groups with reasons, and `comparison_status` (`available` or
`insufficient_groups`). No suppressed estimate is converted to zero.
Differences alone do not establish statistical significance.

## Interpretation and failure behavior

All estimates are aggregate CDC survey statistics. SCD is not an Alzheimer's
diagnosis. State-level analyses cannot identify individual patients, infer
causation, or predict future disease. If a selected state/year/group lacks
enough published data, analysis routes return an explicit insufficient-data
classification rather than inventing a value.
