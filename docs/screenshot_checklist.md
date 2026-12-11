# Dashboard screenshot checklist

Capture these from the **local feature branch** after starting `python3 dashboard.py` and opening `http://127.0.0.1:8050/dashboard/`. Use a wide desktop window so labels and uncertainty text are readable. Save the final images under `docs/screenshots/` and replace the two earlier-version images in the design document. Each caption should state the selected parameters and what the image demonstrates.

| View to capture | Action | Caption should explain |
|---|---|---|
| Priority Index before selection | Open the default 2019–2022 pooled period with all weights at 1 | Coverage (48/51), gray missing states, Top 15 ranking, amber top-ten review rule. |
| Map selection after | Click a colored state such as Texas and scroll to the profile and four-component difference chart | The same selection drives index components and their within-period percentile context. |
| Ranking selection after | Click a state name such as Louisiana in the Top 15 list | State names and bars open the same profile as the map. |
| State search | Type a state name or abbreviation outside the Top 15 into Find a state, then select it | The searchable dropdown opens the same profile and four-component difference chart; a later map or ranking click updates the dropdown. |
| Weight sensitivity | Change one weight to 3 and another to 0 | Document the exact weights and any rank or top-ten-overlap change. |
| Unavailable data | Choose 2022 and inspect coverage; optionally keep a selected state with no complete 2022 profile | Missing/gray is not zero; the 2022 comparison set differs from pooled. |
| Component chart | Select Texas in the pooled Priority Index and hover each bar | Signed percentile-point differences versus the period median, with raw percentage, 95% CI, denominator, and weight on hover. |
| Demographic comparison | Choose a state/year/question with at least two available groups | Published group estimates, confidence intervals, and omitted groups. |
| Data & limitations | Open the tab and show the pipeline numbers | Acquisition, cleaning, analysis, display, and interpretation limits. |

Do not claim that screenshots from an earlier version prove later interactions. The existing ranking and Texas images are historical captures. Keep the final screenshots synchronized with the submitted commit and update the design-document figures accordingly.
