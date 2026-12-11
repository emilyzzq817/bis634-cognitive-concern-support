# Design Document — From Cognitive Concern to Support

Mapping subjective cognitive decline (SCD) and support gaps in the United States using CDC Alzheimer's Disease and Healthy Aging Data (dataset `hfr9-rurv`, Cognitive Decline class, 2015–2022).

> Sections marked *To be completed* are owned by the other team member.

---

## 1. Dataset description and why it is interesting

*To be completed.*

## 2. Acquisition

*To be completed.*

## 3. Permissions and ethics

*To be completed.*

## 4. Provider quality (metadata, license, update cadence, stability, reproducibility)

*To be completed.*

## 5. Data standardization and storage format

*To be completed.*

## 6. Cleaning and preprocessing decisions

*To be completed.*

---

## 7. Analyses

### 7.1 Priority Index

*To be completed.*

### 7.2 Annual change (trend and change analysis)

**Question.** For a chosen indicator, how have published state estimates changed between 2015 and 2022, and how does each state compare with the published US estimate?

**Why this analysis.** The priority index describes levels in one period. A planner also needs to know whether a gap is stable, widening, or narrowing before deciding where to follow up. Because the CDC Cognitive Decline module is optional, each state has only a few scattered survey years, so the analysis must say clearly when the data are too sparse to support a trend.

**Data used.**
- Annual rows only (`yearstart == yearend`), overall stratum only (age = Overall, no second stratum), for the 50 states, DC, and the US.
- CDC rows labeled 2019–2022 are excluded. They are not a separate survey year, so adding them to a yearly series would double-count. In addition, for 38 of the 48 states with such a row, its values are identical to that state's most recent single year in 2019–2022.
- Suppressed or unpublished years are recorded with their reason and are never set to zero or interpolated.

**Method.**
- For each location, list the observed years and the missing years. Each missing year is labeled `not_published` (the state did not field the module or CDC released no estimate) or `suppressed_unreliable` (CDC withheld it because the sample was too small or the relative standard error too large).
- 3 or more observed years: fit an unweighted ordinary least squares line on the actual survey years. Report the slope in percentage points per year as an exploratory trend, together with the first-to-last change.
- Exactly 2 observed years: report only the first-to-last change and label it "two-point change." A line through two points is just their difference, so calling it a trend would overstate the evidence.
- 0 or 1 observed year: report "insufficient data."
- Why unweighted OLS: it is transparent and easy to verify by hand. Inverse-variance weighting with the published confidence intervals is a reasonable alternative, but with three or four points per state the slope is fragile under either choice, and the simpler method keeps that fragility visible rather than suggesting precision.

**User-controlled parameters.** Indicator; first and last year; which states are shown (any subset of 51); whether the US line is shown.

**Results.**
- Coverage per indicator: 29 of 51 jurisdictions have at least three annual observations, 20 have exactly two, and 2 have fewer. Of the 116 state-by-indicator trend fits, 56 rest on exactly three points.
- Median slopes across the 29 states are close to zero: SCD 0.00, functional difficulty −0.10, needs assistance −0.28, talked to a professional −0.38 percentage points per year. Directions differ widely between states.
- Among the 196 state-by-indicator series with at least two observations, the first-year and last-year 95% confidence intervals do not overlap in only 9 cases (SCD 7, needs assistance 1, talked to a professional 1, functional difficulty 0). Non-overlap is a conservative screen, not a formal test, but it shows that most apparent changes are within sampling uncertainty.
- Published US estimates are fairly flat for functional difficulty (36.6–40.1%), needs assistance (31.4–35.3%), and talked to a professional (42.9–47.5%). SCD moves the most: 11.6% in 2019, 8.5% in 2020, 13.1% in 2021. These years coincide with COVID-19 disruption of BRFSS data collection and with a change in the number of states fielding the module (32 → 22 → 15). The US estimate only reflects the states that fielded the module in a given year (as few as 6 in 2018), so a year-to-year change in the US line may reflect which states participated rather than true national change.
- Examples: Connecticut SCD has observations in 2016, 2019, and 2022 (change +4.1 points; exploratory slope +0.68 points/year). Alabama SCD has 2015 and 2019 only (change +1.9 points), so no slope is reported.

**Surprise.** We expected visible trends. Instead, the main finding is stability plus uncertainty: the data rarely support a claim that a state's indicator changed. We consider this result useful, because it warns planners not to read meaning into small year-to-year movements.

### 7.3 Population comparisons (demographic support-gap analysis)

**Question.** Within the same state and survey year, which age, sex, or race/ethnicity groups differ on an indicator, i.e., what does the state average hide?

**Data used.**
- Annual rows only; same state, same year, same question ID.
- Age: 50–64 vs. 65+ (second stratum = Overall).
- Sex and race/ethnicity: age = Overall, groups taken from the second stratum.
- A group is "available" only if it has a numeric estimate and both confidence limits.

**Method.**
- Return every expected group in a fixed order (age 2, sex 2, race/ethnicity 5). Unavailable groups keep their reason (`suppressed_unreliable`, `no_data_available`, `not_published`) and CDC footnote.
- For available groups, report each estimate with its 95% CI and every pairwise percentage-point difference.
- Return a reference value: the state's overall estimate for the same indicator and year, with its CI.
- A comparison is made only when at least two groups are available; otherwise the response states that comparison is not possible.

**Why these choices.**
- Comparing only within the same state and year avoids mixing group differences with differences between states or survey years.
- Showing unavailable groups with their reasons, rather than dropping them, prevents the false impression that a state has no Black or Hispanic respondents, and prevents suppressed values from being read as zero.
- The state overall reference gives context even when only one group is published, which is the most common case for race/ethnicity.

**Coverage (annual, 50 states + DC, 628 state-year-indicator combinations).** Age: both groups available in 611. Sex: both available in 613. Race/ethnicity: 379 have only one available group, 200 have two, 44 have three, 1 has four, 1 has five, and 3 have none. Race/ethnicity comparisons are therefore exploratory and usually impossible.

**Results (descriptive, unweighted average of within-state-year differences, about 150–157 pairs per cell):**

| Comparison | SCD | Functional difficulty | Needs assistance | Talked to a professional |
|---|---|---|---|---|
| 50–64 minus 65+ (pp) | −1.1 | +14.3 | +9.6 | +8.9 |
| Male minus female (pp) | +0.4 | −6.7 | −5.6 | −8.7 |

- Adults aged 50–64 and 65+ report SCD at similar rates. Among those reporting SCD, however, the younger group more often reports functional difficulty, need for assistance, and having talked with a health-care professional.
- Men and women report SCD at similar rates, but men with SCD are on average about 9 points less likely to have discussed it with a professional. This is a concrete example of the "support gap" the project targets.
- Example: Connecticut 2022, talked to a professional, by race/ethnicity — only White non-Hispanic is published (43.3%, CI 33.8–53.2); Black and Hispanic and Native American/Alaskan Native estimates are suppressed, Asian/Pacific Islander is not published; the state overall is 41.5%.

**Surprise.** We expected older adults to report more functional difficulty. A possible explanation, which these data cannot test, is that BRFSS excludes people living in long-term care. Older adults with the most severe impairment may therefore be missing from the 65+ estimates. Work and caregiving demands in the 50–64 group may also make cognitive problems more noticeable.

**Caveats.** The averages above weight every state-year equally and are not population-weighted. Percentage-point differences and CI overlap are not significance tests.

---

## 8. API design

*General design and data/metadata endpoints: To be completed.*

### 8.x Endpoints used by Annual change and Population comparisons

- `GET /api/analysis/trend?state=&indicator=&start_year=&end_year=` — one location (state, DC, or `US`). Returns observed points with CIs, missing years with reasons, and an analysis block (`classification`, `first_to_last_change_pp`, `slope_pp_per_year`). For `US`, each point includes `states_reporting`.
- `GET /api/analysis/trend-multi?states=CT,TX,US|all&indicator=&start_year=&end_year=` — many locations in one request; `all` returns 52 locations. Invalid codes return HTTP 400 with every invalid code listed.
- `GET /api/analysis/demographic-gap?state=&year=&indicator=&group_by=age|sex|race_ethnicity` — available groups with CIs, pairwise differences, excluded groups with reasons, `reference` (state overall), and `metadata.group_order`.

**How the dashboard uses them.** Each Annual change interaction makes one `trend-multi` request rather than up to 52 single-state requests, because each trend computation scans the cleaned table. Each Population comparisons interaction makes one `demographic-gap` request. Both callbacks only rearrange fields returned by the API; no analysis is computed in the dashboard. Full parameter and error documentation is in `docs/api.md`.

---

## 9. Dashboard design

### 9.1 Priority Index tab

*To be completed.*

### 9.2 Annual change tab

**What it shows.** A multi-line chart of published annual estimates (one line per selected state), a US reference line, a sidebar to choose states, and a sortable summary table.

**Why this design, and not the alternatives.**
- *Original single-state chart (replaced).* It showed one state's points on a fixed 0–100% axis. SCD is around 10%, so changes were compressed at the bottom and there was no context from other states.
- *Dumbbell chart of first vs. last year (considered).* It ranks states by change but shows only two years and hides the gaps between them. We kept the first-to-last change in the table instead.
- *Chosen: multi-line chart.* It shows every observed year, lets users compare any set of states, and places each state against the US line.

**Specific choices.**
- Lines connect observed years only and skip missing years (`connectgaps`). Trade-off: a line across a gap can look like continuous change. Mitigations: every observed year has a marker, the table lists the missing years (suppressed years marked with *), and a note under the chart says that missing years are skipped, not interpolated.
- All states are selected by default to show the overall spread. With more than 8 states, state lines become thin gray lines (30% opacity) without a legend, and the hover identifies each state. With 8 or fewer, each state receives a color from a colorblind-safe palette (Okabe–Ito), with a legend and CI error bars.
- The US line is always dark, thick, dashed, and drawn on top. Its hover shows how many states contributed that year.
- The y-axis scales to the data instead of 0–100%, so small changes are visible.
- The table's "Result type" column ("Trend (3+ years)", "Two-point change", "Insufficient data") keeps a two-point difference from being read as a trend.

**What it emphasizes and what it may hide.** It emphasizes direction and the spread across states. It hides CIs when more than 8 states are shown, and connected lines can make sparse series look smoother than the data justify.

### 9.3 Population comparisons tab

**What it shows.** A dot plot: one row per group in a fixed order, a point for the estimate, a horizontal line for the 95% CI, gray italic text for unavailable groups, and a dashed vertical line with a shaded band for the state overall estimate and its CI. A table of pairwise differences appears when at least two groups are available.

**Why this design, and not the alternatives.**
- *Pie chart (rejected).* Each value is a percentage within its own group (e.g., "43% of White adults with SCD talked with a professional"). The values do not add up to 100% and are not shares of one whole, so a pie would be mathematically misleading. With one available group, it would show a full circle. It also cannot show confidence intervals.
- *Bar chart (replaced).* Bars draw attention to length from zero, while the important information is the estimate's position and uncertainty. Thin error bars are visually weaker than thick bars, and an empty slot for a missing group can look like a value of zero.
- *Chosen: dot plot with CIs.* Position and uncertainty are equally visible. Missing groups stay on the axis with their reason in text. The reference line gives context when only one group is available.

**Accessibility and interpretation.** Missing status is communicated in text, not by color alone. A prominent message appears when fewer than two groups are available. A note explains that values are within-group percentages, do not sum to 100%, and that a point difference is not a significance test.

### 9.4 Data & limitations tab

*To be completed.*

---

## 10. Validation

*Overall validation strategy and Priority Index validation: To be completed.*

### 10.x Annual change and Population comparisons

**Automated tests** (part of the 21 passing tests):
- `tests/test_trend.py`:
  - Three points use actual survey years (slope 2.0 for 2015/2017/2022 data) and record missing years.
  - Two points give a change without a slope.
  - Suppressed and pooled rows are never used.
  - The US `states_reporting` count equals an independent recount from the cleaned data.
  - `trend-multi` with `all` returns 52 locations.
  - All invalid codes are reported.
  - The real data contain no duplicate annual overall keys.
- `tests/test_demographic_gap.py`:
  - Pairwise differences and intervals are computed correctly.
  - A suppressed group never becomes zero and blocks a comparison.
  - Real Connecticut 2022 race/ethnicity data return one available and four excluded groups with a valid reference.
  - A missing or suppressed reference returns null with its reason.
  - Real data contain a state-year with both age and sex comparisons.

**Manual checks through the running app.**
- Annual change: CT and AL plus US produced the expected summary rows (CT "Trend (3+ years)", AL "Two-point change"). All 51 states plus US loaded in about 0.4 s.
- Population comparisons, four scenarios:
  - CT 2022 race/ethnicity: 1 of 5 available, reference shown.
  - CT 2022 sex: 2 of 2 available, difference table shown.
  - AL 2015 race/ethnicity: 2 of 5 available.
  - WY 2022 race/ethnicity: 0 of 5; every row labeled, no error.

**What this does not guarantee.** The tests check internal consistency, not agreement with the CDC portal. An external spot check against values displayed on the CDC portal: *to be added.*

---

## 11. Scalability

*Overall pipeline (acquisition, storage, cleaning): To be completed.*

### 11.x Annual change and Population comparisons

**Current bottlenecks.**
- `trend_analysis` scans the whole cleaned long table (about 22,000 rows) for each location. `trend-multi` with `all` therefore performs about 52 full scans (roughly one million row checks), which takes about 0.4 s today.
- `demographic-gap` also scans the full table on every request.
- The table is held in memory as Python dictionaries through `lru_cache`. This is simple, but memory-heavy for its size.

**What breaks as N grows.** With county-level data or many more years, trend requests would grow with locations × rows and take seconds. The dashboard would also have to draw thousands of lines, which is slow to render and unreadable.

**Changes we would make.**
1. Index the cleaned rows once at load time by (location, indicator, period type, year). Each lookup then becomes a dictionary access instead of a full scan. Alternatively, precompute a trend table during processing.
2. Store the cleaned table in Parquet, or in SQLite with an index on these keys, and read only the needed columns.
3. Cache API responses keyed by parameters plus data and method version, so repeated dashboard interactions do not recompute anything.
4. For very many locations, draw a median line and an interquartile band instead of one line per location, and require explicit selection to see individual lines.

---

## 12. Limitations and failure modes

*Overall and Priority Index limitations: To be completed.*

### 12.x Annual change and Population comparisons
- The optional module gives irregular, sparse years. Trends based on three points are fragile, and most observed changes are within sampling uncertainty.
- The US line reflects only participating states each year, so its changes can reflect participation rather than national change. 2020–2021 also overlap with COVID-19 disruption of BRFSS data collection.
- Unweighted OLS ignores differences in precision between years.
- No significance testing for group differences; CI overlap is not a test.
- Race/ethnicity estimates are usually suppressed, so comparisons are possible for only a minority of state-years and should not be read as a full disparity ranking.
- BRFSS excludes people living in institutions such as long-term care, which likely biases older-age estimates downward for severe impairment.
- Q41 measures need for assistance, not unmet need. Q42 records whether a discussion happened, not its quality.
- **Failure modes:**
  - The year range is hard-coded to 2015–2022, so new CDC releases would be rejected until the validation range is updated.
  - If CDC renames stratification IDs or estimate status labels (schema drift), groups would show as "not published," and unknown reasons would display as raw text.
  - If CDC changes the module wording, a series could silently mix two different questions.

---

## 13. Screenshots

*Priority Index and Data & limitations screenshots: To be completed.*

- ![Annual change, default](screenshots/annual_change_all_states.png)
  Annual change with all 51 states (gray) and the US line: shows the spread across states and the US reference.
- ![Annual change, three states](screenshots/annual_change_three_states.png)
  CT, TX, and OH with the US line: colored lines with CIs, plus the summary table with missing years and result type.
- ![Population comparisons, CT 2022 race](screenshots/population_ct_2022_race.png)
  CT 2022, talked to a professional, race/ethnicity: one available group, four labeled missing groups, state overall reference line.
- ![Population comparisons, CT 2022 sex](screenshots/population_ct_2022_sex.png)
  CT 2022, SCD, by sex: two groups with CIs and the pairwise difference table.

---

## 14. Author contributions

- **Junxuan Chen:**
  - Annual change analysis and tab: multi-state trend chart, US reference line with participating-state counts, sidebar selection, summary table with missing years and result type, batch endpoint `/api/analysis/trend-multi`.
  - Population comparisons tab: dot-plot redesign, missing-group reasons, state overall reference (`reference` field in `/api/analysis/demographic-gap`).
  - Related tests and sections 7.2, 7.3, 8.x, 9.2, 9.3, 10.x, 11.x, 12.x, and 13 (Annual change and Population comparisons) of this document.
- **[Teammate]:** *To be completed.*
