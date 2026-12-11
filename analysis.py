"""Analyses over published CDC Cognitive Decline estimates."""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from statistics import median
from functools import lru_cache
from pathlib import Path
from itertools import combinations


WIDE_PATH = Path(__file__).resolve().parent / "data/processed/state_overall_wide.csv"
LONG_PATH = Path(__file__).resolve().parent / "data/processed/cognitive_decline_clean_long.csv"
STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO",
    "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]

COMPONENTS = {
    "scd": "scd_prevalence_pct",
    "function": "functional_difficulty_pct",
    "assistance": "needs_assistance_pct",
    "discussion": "discussion_gap_pct",
}
INDICATORS = {"scd_prevalence", "functional_difficulty", "needs_assistance",
              "talked_to_professional"}
GROUPS = {
    "age": {"5064": "50-64 years", "65PLUS": "65 years or older"},
    "sex": {"MALE": "Male", "FEMALE": "Female"},
    "race_ethnicity": {"WHT": "White, non-Hispanic", "BLK": "Black, non-Hispanic",
                       "HIS": "Hispanic", "ASN": "Asian/Pacific Islander",
                       "NAA": "Native Am/Alaskan Native"},
}


@lru_cache(maxsize=2)
def load_profiles(path: Path = WIDE_PATH) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


@lru_cache(maxsize=2)
def load_long(path: Path = LONG_PATH) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def available_periods(profiles: list[dict[str, str]]) -> list[dict]:
    periods = {}
    for row in profiles:
        key = row["period_label"]
        item = periods.setdefault(key, {"period": key, "period_type": row["period_type"],
                                        "states_with_complete_profile": 0})
        if row["complete_four_indicator_profile"] == "True":
            item["states_with_complete_profile"] += 1
    return sorted(periods.values(), key=lambda item: (item["period_type"], item["period"]))


def _percentile_scores(values: list[float]) -> list[float]:
    """Average-tie percentile ranks in [0, 100]; equal values all receive 50."""
    if len(values) == 1 or len(set(values)) == 1:
        return [50.0] * len(values)
    ordered = sorted(enumerate(values), key=lambda pair: pair[1])
    scores = [0.0] * len(values)
    position = 0
    while position < len(ordered):
        end = position + 1
        while end < len(ordered) and ordered[end][1] == ordered[position][1]:
            end += 1
        score = 100.0 * ((position + end - 1) / 2) / (len(values) - 1)
        for original_index, _ in ordered[position:end]:
            scores[original_index] = score
        position = end
    return scores


def priority_index(profiles: list[dict[str, str]], period: str,
                   weights: dict[str, float]) -> dict:
    if not period:
        raise ValueError("period is required")
    if set(weights) != set(COMPONENTS):
        raise ValueError("weights must define scd, function, assistance, and discussion")
    if any(not math.isfinite(weight) or weight < 0 for weight in weights.values()):
        raise ValueError("weights must be finite, nonnegative numbers")
    total_weight = sum(weights.values())
    if total_weight <= 0:
        raise ValueError("at least one weight must be positive")

    period_rows = [row for row in profiles if row["period_label"] == period]
    if not period_rows:
        raise ValueError(f"unknown period: {period}")
    complete = [row for row in period_rows if row["complete_four_indicator_profile"] == "True"
                and all(row[column] != "" for column in COMPONENTS.values())]
    if not complete:
        raise ValueError(f"no complete state profiles for period: {period}")

    normalized = {
        name: _percentile_scores([float(row[column]) for row in complete])
        for name, column in COMPONENTS.items()
    }
    component_medians = {
        name: round(median(float(row[column]) for row in complete), 3)
        for name, column in COMPONENTS.items()
    }
    results = []
    for index, row in enumerate(complete):
        component_scores = {name: round(scores[index], 3)
                            for name, scores in normalized.items()}
        score = sum(weights[name] * normalized[name][index] for name in COMPONENTS) / total_weight
        results.append({
            "state": row["locationabbr"], "state_name": row["locationdesc"],
            "score": round(score, 3), "component_percentiles": component_scores,
            "component_percentages": {name: float(row[column]) for name, column in COMPONENTS.items()},
            "component_confidence_intervals": {
                name: {
                    "low": float(row[column[:-4] + "_ci_low"]),
                    "high": float(row[column[:-4] + "_ci_high"]),
                } if row[column[:-4] + "_ci_low"] and row[column[:-4] + "_ci_high"] else None
                for name, column in COMPONENTS.items()
            },
        })
    results.sort(key=lambda row: (-row["score"], row["state"]))
    for rank, row in enumerate(results, start=1):
        row["rank"] = rank
    baseline = sorted(
        ((sum(normalized[name][index] for name in COMPONENTS) / len(COMPONENTS),
          row["locationabbr"]) for index, row in enumerate(complete)),
        key=lambda item: (-item[0], item[1]),
    )
    top_count = min(10, len(results))
    selected_top = [row["state"] for row in results[:top_count]]
    baseline_top = [state for _score, state in baseline[:top_count]]
    overlap = len(set(selected_top) & set(baseline_top))
    return {
        "parameters": {"period": period, "weights": weights},
        "data": results,
        "metadata": {
            "period_type": period_rows[0]["period_type"],
            "states_in_period": len(period_rows), "states_included": len(complete),
            "states_excluded": len(period_rows) - len(complete),
            "component_medians": component_medians,
            "normalization": "within-period average-tie percentile rank, 0–100",
            "interpretation": "Exploratory public-health prioritization; not a clinical risk or care-quality score.",
            "denominator_warning": "SCD prevalence and conditional SCD indicators have different denominators.",
            "weight_sensitivity": {
                "reference_weights": {name: 1 for name in COMPONENTS},
                "top_n": top_count,
                "top_n_overlap": overlap,
                "entered_top_n": [state for state in selected_top if state not in baseline_top],
                "left_top_n": [state for state in baseline_top if state not in selected_top],
            },
        },
    }


def trend_analysis(rows: list[dict[str, str]], state: str, indicator: str,
                   start_year: int = 2015, end_year: int = 2022) -> dict:
    if not state or len(state) != 2 or not state.isalpha():
        raise ValueError("state must be a two-letter state/DC abbreviation")
    state = state.upper()
    if indicator not in INDICATORS:
        raise ValueError(f"indicator must be one of: {', '.join(sorted(INDICATORS))}")
    if not 2015 <= start_year <= end_year <= 2022:
        raise ValueError("year range must be within 2015–2022, with start_year <= end_year")
    level = "national" if state == "US" else "state_or_dc"
    by_year = {}
    other_state_values = defaultdict(list)
    reporting = defaultdict(set)
    state_exists = False
    for row in rows:
        if row["locationabbr"] == state and row["location_level"] == level:
            state_exists = True
        if (row["period_type"] != "annual" or row["indicator"] != indicator
                or row["is_overall_stratum"] != "True"
                or not start_year <= int(row["yearstart"]) <= end_year):
            continue
        year = int(row["yearstart"])
        if row["location_level"] == "state_or_dc" and row["analysis_ready"] == "True":
            if state == "US":
                reporting[year].add(row["locationabbr"])
            elif row["locationabbr"] != state:
                other_state_values[year].append(float(row["data_value"]))
        if row["locationabbr"] == state and row["location_level"] == level:
            by_year[year] = row
    if not state_exists:
        raise ValueError(f"unknown state/DC or US abbreviation: {state}")
    observations = []
    missing_years = []
    for year in range(start_year, end_year + 1):
        row = by_year.get(year)
        if row is None:
            missing_years.append({"year": year, "reason": "not_published"})
        elif row["analysis_ready"] != "True":
            missing_years.append({"year": year, "reason": row["estimate_status"]})
        else:
            peer_values = other_state_values[year]
            observations.append({"year": year, "estimate_pct": float(row["data_value"]),
                                 "ci_low": float(row["low_confidence_limit"]),
                                 "ci_high": float(row["high_confidence_limit"]),
                                 "other_states_median_pct": round(median(peer_values), 3)
                                 if peer_values else None,
                                 "other_states_count": len(peer_values)})
            if state == "US":
                observations[-1]["states_reporting"] = len(reporting[year])
    if len(observations) >= 3:
        years = [point["year"] for point in observations]
        values = [point["estimate_pct"] for point in observations]
        mean_year = sum(years) / len(years)
        mean_value = sum(values) / len(values)
        slope = sum((year - mean_year) * (value - mean_value)
                    for year, value in zip(years, values)) / sum(
                        (year - mean_year) ** 2 for year in years)
        classification = "exploratory_trend"
    elif len(observations) == 2:
        slope = None
        classification = "two_point_change"
    else:
        slope = None
        classification = "insufficient_data"
    change = (observations[-1]["estimate_pct"] - observations[0]["estimate_pct"]
              if len(observations) >= 2 else None)
    return {
        "parameters": {"state": state, "indicator": indicator,
                       "start_year": start_year, "end_year": end_year},
        "data": observations,
        "analysis": {"classification": classification,
                     "first_to_last_change_pp": round(change, 3) if change is not None else None,
                     "slope_pp_per_year": round(slope, 3) if slope is not None else None},
        "metadata": {"location_name": next((row.get("locationdesc", state) for row in rows
                                              if row["locationabbr"] == state and row["location_level"] == level), state),
                     "observations_used": len(observations),
                     "missing_years": missing_years,
                     "comparison_method": "Median of other states/DC with analysis-ready overall estimates in the same annual survey year and indicator; no population weighting.",
                     "method": "Unweighted OLS on observed annual point estimates only when n >= 3; no interpolation.",
                     "limitations": "Exploratory descriptive association over time; no causal or future prediction claim."},
    }


def trend_many(rows, states, indicator, start_year=2015, end_year=2022):
    """Return individual trend results from a shared cleaned snapshot."""
    if isinstance(states, str):
        states = states.split(",")
    codes = list(dict.fromkeys(code.strip().upper() for code in states))
    if codes == ["ALL"]:
        codes = [*STATES, "US"]
    invalid = [code or "(empty)" for code in codes if code not in STATES and code != "US"]
    if not codes or invalid:
        raise ValueError("Invalid state codes: " + ", ".join(invalid or ["(empty)"]))
    results = {code: trend_analysis(rows, code, indicator, start_year, end_year) for code in codes}
    return {"parameters": {"states": codes, "indicator": indicator,
                           "start_year": start_year, "end_year": end_year},
            "data": results, "metadata": {"locations_requested": len(codes)}}


def demographic_gap(rows: list[dict[str, str]], state: str, year: int,
                    indicator: str, group_by: str) -> dict:
    if not state or len(state) != 2 or not state.isalpha():
        raise ValueError("state must be a two-letter state/DC abbreviation")
    state = state.upper()
    if not any(row["locationabbr"] == state and row["location_level"] == "state_or_dc"
               for row in rows):
        raise ValueError(f"unknown state/DC abbreviation: {state}")
    if not 2015 <= year <= 2022:
        raise ValueError("year must be within 2015–2022")
    if indicator not in INDICATORS:
        raise ValueError(f"indicator must be one of: {', '.join(sorted(INDICATORS))}")
    if group_by not in GROUPS:
        raise ValueError("group_by must be age, sex, or race_ethnicity")

    selected = [row for row in rows if row["locationabbr"] == state
                and row["location_level"] == "state_or_dc"
                and row["period_type"] == "annual" and int(row["yearstart"]) == year
                and row["indicator"] == indicator]
    overall = next((row for row in selected if row["stratificationid1"] == "AGE_OVERALL"
                    and row["stratificationid2"] == "OVERALL"), None)
    reference = None
    reference_reason = "not_published"
    if overall is not None:
        reference_reason = overall["estimate_status"]
        if overall["analysis_ready"] == "True":
            reference = {"label": "State overall", "estimate_pct": float(overall["data_value"]),
                         "ci_low": float(overall["low_confidence_limit"]),
                         "ci_high": float(overall["high_confidence_limit"])}
            reference_reason = None
    if group_by == "age":
        selected = [row for row in selected if row["stratificationid2"] == "OVERALL"]
        by_group = {row["stratificationid1"]: row for row in selected}
    else:
        category = "Sex" if group_by == "sex" else "Race/Ethnicity"
        selected = [row for row in selected if row["stratificationid1"] == "AGE_OVERALL"
                    and row["stratificationcategory2"] == category]
        by_group = {row["stratificationid2"]: row for row in selected}

    available = []
    excluded = []
    for group_id, label in GROUPS[group_by].items():
        row = by_group.get(group_id)
        if row is None:
            excluded.append({"group_id": group_id, "group": label,
                             "reason": "not_published"})
        elif row["analysis_ready"] != "True":
            excluded.append({"group_id": group_id, "group": label,
                             "reason": row["estimate_status"],
                             "footnote": row["data_value_footnote"] or None})
        else:
            available.append({"group_id": group_id, "group": label,
                              "estimate_pct": float(row["data_value"]),
                              "ci_low": float(row["low_confidence_limit"]),
                              "ci_high": float(row["high_confidence_limit"])})
    comparisons = []
    for first, second in combinations(available, 2):
        difference = first["estimate_pct"] - second["estimate_pct"]
        comparisons.append({"group_1": first["group"], "group_2": second["group"],
                            "difference_pp_group_1_minus_2": round(difference, 3),
                            "absolute_difference_pp": round(abs(difference), 3)})
    return {
        "parameters": {"state": state, "year": year, "indicator": indicator,
                       "group_by": group_by},
        "data": available, "comparisons": comparisons, "reference": reference,
        "metadata": {"group_order": list(GROUPS[group_by].values()),
                     "reference_reason": reference_reason, "groups_expected": len(GROUPS[group_by]),
                     "groups_available": len(available), "groups_excluded": excluded,
                     "comparison_status": "available" if comparisons else "insufficient_groups",
                     "denominator_note": "Q30 is among the selected age population; Q31/Q41/Q42 are among respondents reporting SCD.",
                     "limitations": "Within-state annual percentage-point comparisons only; no significance or individual-level inference."},
    }
