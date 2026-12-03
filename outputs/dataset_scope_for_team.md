# Dataset Scope for the Cognitive Concern to Support Project

## Data source

We use the CDC **Alzheimer's Disease and Healthy Aging Data** dataset
(`hfr9-rurv`) and retain only records in the `Cognitive Decline` class.

Dataset page:
https://data.cdc.gov/Healthy-Aging/Alzheimer-s-Disease-and-Healthy-Aging-Data/hfr9-rurv/about_data

The downloaded Cognitive Decline extract contains 22,182 records covering
2015–2022. It includes both annual estimates and pooled 2019–2022 estimates.

## Fields retained

- State or District of Columbia
- Survey year or pooled year range
- Indicator name and full CDC question
- Percentage estimate
- Lower and upper confidence limits
- Available population stratification
- Suppression or missing-data status
- CDC footnote symbol and footnote text
- CDC question, topic, location, and stratification identifiers

## Population stratification actually available in this published table

The dataset does not contain a separate education field. The available
stratification structure is:

- Age group: `Overall`, `50-64 years`, and `65 years or older`
- A second dimension of either:
  - Overall
  - Sex: `Male` or `Female`
  - Race/ethnicity: White non-Hispanic, Black non-Hispanic, Hispanic,
    Asian/Pacific Islander, or Native American/Alaska Native

The broader CDC BRFSS Cognitive Decline Module is administered to adults aged
45 and older, but this published Healthy Aging table reports the age groups
shown above. Our dashboard and report will describe the population represented
in the downloaded table rather than assuming that every BRFSS variable or
stratification is included.

## Four indicators available in the dataset

| CDC ID | Project indicator | Question answered |
|---|---|---|
| Q30 | Subjective cognitive decline | Where and among which reported groups is worsening memory loss or confusion more common? |
| Q31 | Functional difficulty associated with SCD | Among adults reporting SCD or memory loss, how often does it interfere with social activities or household chores? |
| Q41 | Need for assistance | Among adults reporting SCD or memory loss, how often do they report needing assistance with day-to-day activities? |
| Q42 | Discussion with a health-care professional | Among adults reporting SCD or memory loss, how often do they report discussing it with a health-care professional? |

## Important correction

The published `hfr9-rurv` table does **not** include a separate indicator for
whether people who need assistance can consistently obtain it. Although the
full CDC Cognitive Decline Module asks about the ability to get needed help,
that measure is not present among the four Cognitive Decline questions in this
download.

We must therefore use the term **need for assistance**, not **unmet assistance**
or **ability to obtain assistance**. The data cannot directly establish that
needed assistance was unavailable.

## Analyses supported by the available data

### 1. Priority index

The index can combine standardized versions of:

- SCD prevalence
- Functional difficulty
- Need for assistance
- Health-care discussion gap, calculated transparently as
  `100 - percentage who talked with a professional`

The components have different denominators, so their raw percentages must not
be added directly. The result will be described as a transparent prioritization
index, not a clinical risk score or healthcare-quality measure.

### 2. Trend and change analysis

Annual trends can be evaluated only for states with sufficient repeated annual
observations. Pooled 2019–2022 estimates will remain separate from annual
series. Missing years will not be interpolated.

### 3. Demographic support-gap analysis

The available subgroup analysis can compare age, sex, and race/ethnicity where
estimates are not suppressed. Education comparisons are not supported by this
published table.

## Interpretation limits

- SCD is self-reported and is not an Alzheimer's disease, dementia, or mild
  cognitive impairment diagnosis.
- The data are aggregate estimates and cannot establish an individual care
  pathway or causal relationship.
- Missing, unavailable, and statistically unreliable estimates are retained as
  distinct statuses and are never converted to zero.
- Different indicators use different denominators.
- State participation varies by year because the Cognitive Decline Module is
  optional.

