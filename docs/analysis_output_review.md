# Analysis output review

Reviewed against the processed CDC snapshot on 2026-12-07. Examples were run through the analysis functions and the Flask API. The revised dashboard was opened locally to inspect the charts and text.

| View | Selection | Observed result | Interpretation check |
|---|---|---|---|
| Priority Index | 2019–2022 pooled, four weights = 1 | 48 of 51 states/DC have a complete profile; top three are TX (80.053), LA (76.596), AL (76.330) | The UI now uses 51 as the jurisdiction denominator and marks unscored states gray. Scores are within-period weighted percentile ranks. |
| Priority Index | 2022 annual, four weights = 1 | 18 of 51 states/DC have a complete profile | The UI labels the selected period and does not imply that the other 33 states have zero need. |
| Annual change | CT, Q30, 2015–2022 | Published points: 2016, 2019, 2022; first-to-last change +4.1 percentage points; exploratory slope +0.683 percentage points/year | Five years lack a published point. The chart shows only observed markers and a confidence interval for each. |
| Annual change | AL, Q30, 2015–2022 | Published points: 2015 and 2019; change +1.9 percentage points; no slope | Correctly labeled as a two-point change, not a trend. |
| Population comparisons | CT, 2022, Q30, sex | Male 12.1%; female 11.3%; difference +0.8 percentage points | Both estimates and their confidence intervals are shown. The difference is descriptive, not a significance test. |
| Population comparisons | AL, 2015, Q31, race/ethnicity | White non-Hispanic 45.2%; Black non-Hispanic 61.3%; three other groups unavailable or suppressed | Omitted groups and reasons are reported rather than displayed as zero. |
| Population comparisons | WY, 2022, Q41, race/ethnicity | No published group estimates | The UI reports insufficient groups and shows an empty-state message. |

## Display changes after review

- Replaced the Priority Index's misleading `48 of 48 published profiles` text with `48 of 51 states/DC` for the pooled period.
- Made the Annual change vertical scale respond to the published confidence intervals, while keeping its bounds within 0–100%. Only actual survey years are marked; missing years are not interpolated.
- Changed Population comparisons from bars on a 0–100% axis to points with horizontal confidence intervals, making nearby group estimates easier to inspect.
- Added explicit empty-state text and more readable coverage/status messages.
- Unified the header, tabs, sliders, map, charts, and information panels under one responsive visual style.

The examples above verify selected outputs, not every possible filter combination. The 13 existing automated tests also pass.
