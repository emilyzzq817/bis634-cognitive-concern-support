"""Priority index over one published CDC survey period at a time."""

from __future__ import annotations

import csv
import math
from pathlib import Path


WIDE_PATH = Path(__file__).resolve().parent / "data/processed/state_overall_wide.csv"
COMPONENTS = {
    "scd": "scd_prevalence_pct",
    "function": "functional_difficulty_pct",
    "assistance": "needs_assistance_pct",
    "discussion": "discussion_gap_pct",
}


def load_profiles(path: Path = WIDE_PATH) -> list[dict[str, str]]:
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
    results = []
    for index, row in enumerate(complete):
        component_scores = {name: round(scores[index], 3)
                            for name, scores in normalized.items()}
        score = sum(weights[name] * normalized[name][index] for name in COMPONENTS) / total_weight
        results.append({
            "state": row["locationabbr"], "state_name": row["locationdesc"],
            "score": round(score, 3), "component_percentiles": component_scores,
            "component_percentages": {name: float(row[column]) for name, column in COMPONENTS.items()},
        })
    results.sort(key=lambda row: (-row["score"], row["state"]))
    for rank, row in enumerate(results, start=1):
        row["rank"] = rank
    return {
        "parameters": {"period": period, "weights": weights},
        "data": results,
        "metadata": {
            "period_type": period_rows[0]["period_type"],
            "states_in_period": len(period_rows), "states_included": len(complete),
            "states_excluded": len(period_rows) - len(complete),
            "normalization": "within-period average-tie percentile rank, 0–100",
            "interpretation": "Exploratory public-health prioritization; not a clinical risk or care-quality score.",
            "denominator_warning": "SCD prevalence and conditional SCD indicators have different denominators.",
        },
    }
