#!/usr/bin/env python3
"""Validate and prepare CDC Cognitive Decline data for the BIS 634 project."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import pandas as pd


DATASET_ID = "hfr9-rurv"

INDICATORS = {
    "Q30": {
        "indicator": "scd_prevalence",
        "short_label": "Subjective cognitive decline",
        "priority_direction": "higher_is_larger_gap",
        "denominator_note": (
            "Respondents in the selected age stratum; this is the only component "
            "whose denominator is not restricted to respondents reporting SCD."
        ),
    },
    "Q31": {
        "indicator": "functional_difficulty",
        "short_label": "Functional difficulty associated with SCD",
        "priority_direction": "higher_is_larger_gap",
        "denominator_note": "Respondents reporting subjective cognitive decline or memory loss.",
    },
    "Q41": {
        "indicator": "needs_assistance",
        "short_label": "Needs assistance with day-to-day activities",
        "priority_direction": "higher_is_larger_gap",
        "denominator_note": "Respondents reporting subjective cognitive decline or memory loss.",
    },
    "Q42": {
        "indicator": "talked_to_professional",
        "short_label": "Discussed cognitive concern with a health-care professional",
        "priority_direction": "lower_is_larger_gap",
        "denominator_note": "Respondents reporting subjective cognitive decline or memory loss.",
    },
}

REQUIRED_COLUMNS = {
    "rowid",
    "yearstart",
    "yearend",
    "locationabbr",
    "locationdesc",
    "datasource",
    "class",
    "topic",
    "question",
    "data_value_unit",
    "data_value_type",
    "data_value",
    "data_value_footnote_symbol",
    "data_value_footnote",
    "low_confidence_limit",
    "high_confidence_limit",
    "stratificationcategory1",
    "stratification1",
    "stratificationcategory2",
    "stratification2",
    "geolocation",
    "classid",
    "topicid",
    "questionid",
    "locationid",
    "stratificationcategoryid1",
    "stratificationid1",
    "stratificationcategoryid2",
    "stratificationid2",
}

ANALYTICAL_KEY = [
    "yearstart",
    "yearend",
    "locationabbr",
    "questionid",
    "stratificationid1",
    "stratificationid2",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_coordinates(value: object) -> tuple[float | None, float | None]:
    if not isinstance(value, str):
        return None, None
    match = re.fullmatch(r"\s*POINT \(([-+0-9.eE]+) ([-+0-9.eE]+)\)\s*", value)
    if not match:
        return None, None
    return float(match.group(1)), float(match.group(2))


def location_level(location_id: int) -> str:
    if 1 <= location_id <= 56:
        return "state_or_dc"
    if location_id == 72:
        return "territory"
    if location_id == 59:
        return "national"
    if 9001 <= location_id <= 9004:
        return "region"
    return "other"


def estimate_status(row: pd.Series) -> str:
    if pd.notna(row["data_value"]):
        if pd.isna(row["low_confidence_limit"]) or pd.isna(row["high_confidence_limit"]):
            return "available_no_confidence_interval"
        return "available"
    symbol = row["data_value_footnote_symbol"]
    if symbol == "****":
        return "suppressed_unreliable"
    if symbol == "~":
        return "no_data_available"
    return "missing_other"


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n")


def build_codebook(clean: pd.DataFrame) -> pd.DataFrame:
    records = []
    for question_id, config in INDICATORS.items():
        source = clean.loc[clean["questionid"] == question_id].iloc[0]
        records.append(
            {
                "questionid": question_id,
                "topicid": source["topicid"],
                "indicator": config["indicator"],
                "short_label": config["short_label"],
                "source_question": source["question"],
                "unit": source["data_value_unit"],
                "priority_direction": config["priority_direction"],
                "denominator_note": config["denominator_note"],
                "clinical_interpretation_warning": (
                    "Self-reported public-health indicator; not an Alzheimer’s "
                    "disease, dementia, or mild cognitive impairment diagnosis."
                ),
            }
        )
    return pd.DataFrame.from_records(records)


def process(raw_path: Path, metadata_path: Path | None, output_dir: Path, report_dir: Path) -> dict:
    raw = pd.read_csv(raw_path, low_memory=False)
    missing_columns = sorted(REQUIRED_COLUMNS - set(raw.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    if set(raw["class"].dropna().unique()) != {"Cognitive Decline"}:
        raise ValueError("Raw extract contains records outside the Cognitive Decline class")
    observed_questions = set(raw["questionid"].dropna().unique())
    expected_questions = set(INDICATORS)
    if observed_questions != expected_questions:
        raise ValueError(
            f"Question-ID mismatch. Expected {sorted(expected_questions)}, "
            f"observed {sorted(observed_questions)}"
        )

    clean = raw.copy()
    integer_columns = ["yearstart", "yearend", "locationid"]
    numeric_columns = ["data_value", "low_confidence_limit", "high_confidence_limit"]
    for column in integer_columns:
        clean[column] = pd.to_numeric(clean[column], errors="raise").astype("int64")
    for column in numeric_columns:
        clean[column] = pd.to_numeric(clean[column], errors="coerce")

    clean["indicator"] = clean["questionid"].map(
        {key: value["indicator"] for key, value in INDICATORS.items()}
    )
    clean["period_type"] = clean.apply(
        lambda row: "annual" if row["yearstart"] == row["yearend"] else "pooled",
        axis=1,
    )
    clean["period_label"] = clean.apply(
        lambda row: str(row["yearstart"])
        if row["yearstart"] == row["yearend"]
        else f'{row["yearstart"]}-{row["yearend"]}',
        axis=1,
    )
    clean["location_level"] = clean["locationid"].map(location_level)
    coordinates = clean["geolocation"].map(parse_coordinates)
    clean["longitude"] = coordinates.map(lambda pair: pair[0])
    clean["latitude"] = coordinates.map(lambda pair: pair[1])
    clean["estimate_status"] = clean.apply(estimate_status, axis=1)
    clean["has_numeric_estimate"] = clean["data_value"].notna()
    clean["has_complete_confidence_interval"] = (
        clean["low_confidence_limit"].notna()
        & clean["high_confidence_limit"].notna()
    )
    clean["analysis_ready"] = (
        clean["has_numeric_estimate"] & clean["has_complete_confidence_interval"]
    )
    clean["is_overall_stratum"] = (
        (clean["stratificationid1"] == "AGE_OVERALL")
        & (clean["stratificationid2"] == "OVERALL")
    )
    clean["analysis_key"] = clean[ANALYTICAL_KEY].astype(str).agg("|".join, axis=1)

    reverse = clean["questionid"] == "Q42"
    clean["priority_value_pct"] = clean["data_value"]
    clean["priority_ci_low"] = clean["low_confidence_limit"]
    clean["priority_ci_high"] = clean["high_confidence_limit"]
    clean.loc[reverse, "priority_value_pct"] = 100 - clean.loc[reverse, "data_value"]
    clean.loc[reverse, "priority_ci_low"] = 100 - clean.loc[reverse, "high_confidence_limit"]
    clean.loc[reverse, "priority_ci_high"] = 100 - clean.loc[reverse, "low_confidence_limit"]

    duplicate_keys = int(clean.duplicated(ANALYTICAL_KEY).sum())
    invalid_ci = clean[
        clean["has_complete_confidence_interval"]
        & ~(
            (clean["low_confidence_limit"] >= 0)
            & (clean["low_confidence_limit"] <= clean["data_value"])
            & (clean["data_value"] <= clean["high_confidence_limit"])
            & (clean["high_confidence_limit"] <= 100)
        )
    ]
    out_of_range = clean[
        clean["has_numeric_estimate"] & ~clean["data_value"].between(0, 100)
    ]
    if duplicate_keys:
        raise ValueError(f"Found {duplicate_keys} duplicate analytical keys")
    if not invalid_ci.empty:
        raise ValueError(f"Found {len(invalid_ci)} invalid confidence intervals")
    if not out_of_range.empty:
        raise ValueError(f"Found {len(out_of_range)} estimates outside 0-100")

    preferred_columns = [
        "analysis_key",
        "yearstart",
        "yearend",
        "period_label",
        "period_type",
        "locationabbr",
        "locationdesc",
        "locationid",
        "location_level",
        "latitude",
        "longitude",
        "questionid",
        "topicid",
        "indicator",
        "question",
        "data_value",
        "low_confidence_limit",
        "high_confidence_limit",
        "priority_value_pct",
        "priority_ci_low",
        "priority_ci_high",
        "estimate_status",
        "has_numeric_estimate",
        "has_complete_confidence_interval",
        "analysis_ready",
        "data_value_footnote_symbol",
        "data_value_footnote",
        "stratificationcategory1",
        "stratification1",
        "stratificationid1",
        "stratificationcategory2",
        "stratification2",
        "stratificationid2",
        "is_overall_stratum",
        "rowid",
        "datasource",
        "data_value_unit",
        "data_value_type",
    ]
    clean_output = clean[preferred_columns].sort_values(ANALYTICAL_KEY).reset_index(drop=True)

    states = clean_output[
        (clean_output["location_level"] == "state_or_dc")
        & clean_output["is_overall_stratum"]
        & clean_output["analysis_ready"]
    ].copy()

    wide_index = [
        "yearstart",
        "yearend",
        "period_label",
        "period_type",
        "locationabbr",
        "locationdesc",
        "locationid",
        "latitude",
        "longitude",
    ]
    value_wide = states.pivot(index=wide_index, columns="indicator", values="data_value")
    low_wide = states.pivot(index=wide_index, columns="indicator", values="low_confidence_limit")
    high_wide = states.pivot(index=wide_index, columns="indicator", values="high_confidence_limit")
    value_wide.columns = [f"{column}_pct" for column in value_wide.columns]
    low_wide.columns = [f"{column}_ci_low" for column in low_wide.columns]
    high_wide.columns = [f"{column}_ci_high" for column in high_wide.columns]
    wide = pd.concat([value_wide, low_wide, high_wide], axis=1).reset_index()
    if "talked_to_professional_pct" in wide:
        wide["discussion_gap_pct"] = 100 - wide["talked_to_professional_pct"]
        wide["discussion_gap_ci_low"] = 100 - wide["talked_to_professional_ci_high"]
        wide["discussion_gap_ci_high"] = 100 - wide["talked_to_professional_ci_low"]
    component_columns = [
        "scd_prevalence_pct",
        "functional_difficulty_pct",
        "needs_assistance_pct",
        "talked_to_professional_pct",
    ]
    wide["complete_four_indicator_profile"] = wide[component_columns].notna().all(axis=1)
    wide = wide.sort_values(["yearstart", "yearend", "locationabbr"]).reset_index(drop=True)

    demographics = clean_output[
        (clean_output["location_level"] == "state_or_dc")
        & clean_output["analysis_ready"]
        & ~clean_output["is_overall_stratum"]
    ].copy()

    coverage_base = clean_output[
        (clean_output["location_level"] == "state_or_dc")
        & clean_output["is_overall_stratum"]
    ].copy()
    coverage = (
        coverage_base.assign(available=coverage_base["analysis_ready"].astype(int))
        .pivot_table(
            index=[
                "yearstart",
                "yearend",
                "period_label",
                "period_type",
                "locationabbr",
                "locationdesc",
            ],
            columns="indicator",
            values="available",
            aggfunc="max",
            fill_value=0,
        )
        .reset_index()
    )
    for indicator in [config["indicator"] for config in INDICATORS.values()]:
        if indicator not in coverage:
            coverage[indicator] = 0
    coverage["available_indicator_count"] = coverage[
        [config["indicator"] for config in INDICATORS.values()]
    ].sum(axis=1)
    coverage["complete_four_indicator_profile"] = coverage["available_indicator_count"] == 4
    coverage = coverage.sort_values(["yearstart", "yearend", "locationabbr"])

    missingness = (
        clean_output.groupby(
            [
                "questionid",
                "indicator",
                "stratificationcategory1",
                "stratification1",
                "stratificationcategory2",
                "estimate_status",
            ],
            dropna=False,
        )
        .size()
        .rename("row_count")
        .reset_index()
        .sort_values(["questionid", "stratification1", "stratificationcategory2", "estimate_status"])
    )

    codebook = build_codebook(clean)
    write_csv(clean_output, output_dir / "cognitive_decline_clean_long.csv")
    write_csv(states, output_dir / "state_overall_long.csv")
    write_csv(wide, output_dir / "state_overall_wide.csv")
    write_csv(demographics, output_dir / "demographic_long.csv")
    write_csv(codebook, output_dir / "indicator_codebook.csv")
    write_csv(coverage, report_dir / "coverage_state_period.csv")
    write_csv(missingness, report_dir / "missingness_summary.csv")

    metadata = {}
    if metadata_path and metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())

    rows_updated_epoch = metadata.get("rowsUpdatedAt")
    rows_updated_utc = (
        dt.datetime.fromtimestamp(rows_updated_epoch, tz=dt.timezone.utc).isoformat()
        if rows_updated_epoch
        else None
    )
    summary = {
        "dataset_id": DATASET_ID,
        "source_name": metadata.get("name", "Alzheimer's Disease and Healthy Aging Data"),
        "source_rows_updated_at_utc": rows_updated_utc,
        "raw_file": raw_path.name,
        "raw_sha256": sha256(raw_path),
        "raw_rows": int(len(raw)),
        "raw_columns": int(len(raw.columns)),
        "clean_rows": int(len(clean_output)),
        "numeric_estimate_rows": int(clean_output["has_numeric_estimate"].sum()),
        "analysis_ready_rows": int(clean_output["analysis_ready"].sum()),
        "numeric_rows_without_confidence_intervals": int(
            (clean_output["has_numeric_estimate"] & ~clean_output["has_complete_confidence_interval"]).sum()
        ),
        "missing_or_suppressed_rows": int((~clean_output["has_numeric_estimate"]).sum()),
        "annual_rows": int((clean_output["period_type"] == "annual").sum()),
        "pooled_rows": int((clean_output["period_type"] == "pooled").sum()),
        "state_overall_numeric_rows": int(len(states)),
        "state_period_profiles": int(len(wide)),
        "complete_state_period_profiles": int(wide["complete_four_indicator_profile"].sum()),
        "demographic_numeric_rows": int(len(demographics)),
        "analytical_key_duplicates": duplicate_keys,
        "source_rowid_duplicates": int(raw["rowid"].duplicated().sum()),
        "invalid_confidence_intervals": int(len(invalid_ci)),
        "out_of_range_estimates": int(len(out_of_range)),
        "question_ids": sorted(observed_questions),
        "years": sorted(int(value) for value in clean["yearstart"].unique()),
        "period_labels": sorted(clean["period_label"].unique()),
        "interpretation_notes": [
            "Q41 measures need for assistance, not inability to obtain assistance.",
            "Q42 is reversed as 100 minus the reported discussion percentage only for priority-gap analyses.",
            "Annual and 2019-2022 pooled estimates must not be combined in one trend series.",
            "SCD is self-reported and is not an Alzheimer’s disease or dementia diagnosis.",
            "Component percentages have different denominators and require standardization before a composite index.",
        ],
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "qa_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    )

    status_counts = clean_output["estimate_status"].value_counts().to_dict()
    status_table = "| status | rows |\n|---|---:|\n" + "\n".join(
        f"| {status} | {count:,} |" for status, count in status_counts.items()
    )
    qa_markdown = f"""# CDC Cognitive Decline Processing QA

## Source

- Dataset ID: `{DATASET_ID}`
- Raw snapshot: `{raw_path.name}`
- SHA-256: `{summary['raw_sha256']}`
- Raw dimensions: {summary['raw_rows']:,} rows × {summary['raw_columns']} columns

## Validation results

- Analytical-key duplicates: {duplicate_keys}
- Source `rowid` duplicates: {summary['source_rowid_duplicates']:,}
- Invalid confidence intervals: {summary['invalid_confidence_intervals']}
- Estimates outside 0–100: {summary['out_of_range_estimates']}
- Numeric estimates: {summary['numeric_estimate_rows']:,}
- Analysis-ready estimates with confidence intervals: {summary['analysis_ready_rows']:,}
- Numeric estimates without confidence intervals: {summary['numeric_rows_without_confidence_intervals']:,}
- Missing or suppressed estimates: {summary['missing_or_suppressed_rows']:,}
- Annual rows: {summary['annual_rows']:,}
- Pooled 2019–2022 rows: {summary['pooled_rows']:,}

## Estimate status counts

{status_table}

## Analysis-ready outputs

- Numeric overall state/DC rows: {summary['state_overall_numeric_rows']:,}
- State-period profiles: {summary['state_period_profiles']:,}
- Complete four-indicator profiles: {summary['complete_state_period_profiles']:,}
- Numeric demographic rows: {summary['demographic_numeric_rows']:,}

## Required interpretation notes

1. Q41 measures need for assistance. It does not measure whether assistance was unavailable.
2. Q42 is converted to a discussion-gap component as `100 - percentage who talked to a professional` only for priority analyses.
3. Annual and 2019–2022 pooled estimates are stored separately and must not be combined in one trend series.
4. SCD is self-reported and is not an Alzheimer’s disease or dementia diagnosis.
5. The four components have different denominators. Standardize them before constructing a composite priority index.
6. `rowid` is not unique in this extract; use `analysis_key` instead.
"""
    (report_dir / "qa_report.md").write_text(qa_markdown)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--report-dir", type=Path, default=Path("data/reports"))
    args = parser.parse_args()
    summary = process(args.raw, args.metadata, args.output_dir, args.report_dir)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

