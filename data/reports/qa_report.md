# CDC Cognitive Decline Processing QA

## Source

- Dataset ID: `hfr9-rurv`
- Raw snapshot: `cdc_cognitive_decline_2015_2022_2026-12-01.csv`
- SHA-256: `29ce2e6a7c43ab00cac850f2e943b033611035fbafd4b3101b847d25996efcf3`
- Raw dimensions: 22,182 rows × 31 columns

## Validation results

- Analytical-key duplicates: 0
- Source `rowid` duplicates: 19,198
- Invalid confidence intervals: 0
- Estimates outside 0–100: 0
- Numeric estimates: 14,136
- Analysis-ready estimates with confidence intervals: 14,039
- Numeric estimates without confidence intervals: 97
- Missing or suppressed estimates: 8,046
- Annual rows: 18,051
- Pooled 2019–2022 rows: 4,131

## Estimate status counts

| status | rows |
|---|---:|
| available | 14,039 |
| suppressed_unreliable | 5,911 |
| no_data_available | 2,135 |
| available_no_confidence_interval | 97 |

## Analysis-ready outputs

- Numeric overall state/DC rows: 820
- State-period profiles: 205
- Complete four-indicator profiles: 205
- Numeric demographic rows: 9,003

## Required interpretation notes

1. Q41 measures need for assistance. It does not measure whether assistance was unavailable.
2. Q42 is converted to a discussion-gap component as `100 - percentage who talked to a professional` only for priority analyses.
3. Annual and 2019–2022 pooled estimates are stored separately and must not be combined in one trend series.
4. SCD is self-reported and is not an Alzheimer’s disease or dementia diagnosis.
5. The four components have different denominators. Standardize them before constructing a composite priority index.
6. `rowid` is not unique in this extract; use `analysis_key` instead.
