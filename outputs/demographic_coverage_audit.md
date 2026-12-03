# Demographic coverage audit

Source: CDC `hfr9-rurv` Cognitive Decline extract saved on 2026-12-01. Counts below cover the 50 states and DC, annual observations only. Each record is one state, year, indicator, age stratum, and optional second stratum. `Available` means a numeric estimate with confidence interval.

| Indicator | Age overall available / total | Sex available / total | Race/ethnicity available / total |
|---|---:|---:|---:|
| Q30 SCD | 471 / 471 (100.0%) | 938 / 942 (99.6%) | 784 / 2,353 (33.3%) |
| Q31 Functional difficulty | 463 / 471 (98.3%) | 817 / 942 (86.7%) | 531 / 2,048 (25.9%) |
| Q41 Need for assistance | 465 / 471 (98.7%) | 791 / 942 (84.0%) | 526 / 2,049 (25.7%) |
| Q42 Talked to professional | 465 / 471 (98.7%) | 850 / 942 (90.2%) | 537 / 2,049 (26.2%) |

For age comparisons, both 50–64 and 65+ estimates are available in **611 of 628** state-year-indicator combinations. For sex, both male and female estimates are available in **613 of 628** combinations. These support the required demographic analysis.

Race/ethnicity is much sparser. With age set to Overall, among 628 state-year-indicator combinations, 379 have only one available race/ethnicity group, 200 have two, 44 have three, one has four, one has five, and three have none. A comparison should appear only when at least two specifically named groups have available estimates in the same state, year, and indicator. The UI must show which groups were omitted and why. This is exploratory coverage, not a complete racial/ethnic disparity ranking.

## Analysis inclusion rules

1. Compare groups only within the same state, same **annual** year, and same question ID. Keep pooled 2019–2022 records separate.
2. For age, use records whose second stratum is Overall; compare 50–64 with 65+.
3. For sex and race/ethnicity, set the age stratum to Overall, then compare available groups in the second stratum.
4. Require a numeric point estimate and both confidence limits. Preserve suppressed and unavailable records in the coverage report, without imputing them as zero.
5. Report the absolute percentage point difference and both groups' published confidence intervals. Do not infer statistical significance from interval overlap alone.
6. Q41 measures **need for assistance**, not failure to obtain help. Education is absent from this release.

The source is a published aggregate dataset. A subgroup comparison does not identify an individual care pathway or explain the cause of a difference.
