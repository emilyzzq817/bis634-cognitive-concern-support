"""BIS 634 API foundation. Run with `flask --app app run --debug`."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from flask import Flask, jsonify, redirect, request

from analysis import (COMPONENTS, available_periods, demographic_gap, load_long,
                      load_profiles, priority_index, trend_analysis, trend_many)


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "processed" / "cognitive_decline_clean_long.csv"
ALLOWED_FILTERS = {
    "state": "locationabbr",
    "year": "yearstart",
    "period_type": "period_type",
    "indicator": "indicator",
    "age": "stratification1",
    "stratum_category": "stratificationcategory2",
    "stratum": "stratification2",
    "estimate_status": "estimate_status",
}
NUMERIC_FIELDS = {
    "yearstart", "yearend", "data_value", "low_confidence_limit",
    "high_confidence_limit", "priority_value_pct", "priority_ci_low",
    "priority_ci_high", "latitude", "longitude",
}
BOOLEAN_FIELDS = {
    "has_numeric_estimate", "has_complete_confidence_interval",
    "analysis_ready", "is_overall_stratum",
}


def _typed(row: dict[str, str]) -> dict:
    result = {}
    for key, value in row.items():
        if value == "":
            result[key] = None
        elif key in NUMERIC_FIELDS:
            result[key] = float(value) if "." in value else int(value)
        elif key in BOOLEAN_FIELDS:
            result[key] = value.lower() == "true"
        else:
            result[key] = value
    return result


def _integer_arg(name: str, default: int) -> int:
    try:
        return int(request.args.get(name, str(default)))
    except ValueError as error:
        raise ValueError(f"{name} must be an integer") from error


def create_app(data_path: Path = DATA_PATH) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def home():
        return redirect("/dashboard/")

    @app.get("/api/schema")
    def schema():
        with data_path.open(newline="", encoding="utf-8") as file:
            columns = next(csv.reader(file))
        return jsonify({
            "dataset": "CDC hfr9-rurv Cognitive Decline, cleaned long table",
            "columns": columns,
            "numeric_fields": sorted(NUMERIC_FIELDS),
            "boolean_fields": sorted(BOOLEAN_FIELDS),
            "filters": ALLOWED_FILTERS,
            "notes": [
                "Q41 means need for assistance, not unmet assistance.",
                "Annual and pooled observations must not be mixed in trend analysis.",
                "A null estimate may mean suppressed or unavailable; inspect estimate_status and footnote.",
            ],
        })

    @app.get("/api/data/cleaned")
    def cleaned_data():
        try:
            limit = int(request.args.get("limit", "100"))
            offset = int(request.args.get("offset", "0"))
        except ValueError:
            return jsonify({"error": "limit and offset must be integers"}), 400
        if not 1 <= limit <= 500 or offset < 0:
            return jsonify({"error": "limit must be 1–500 and offset must be nonnegative"}), 400
        unknown = set(request.args) - set(ALLOWED_FILTERS) - {"limit", "offset"}
        if unknown:
            return jsonify({"error": "unknown parameters", "parameters": sorted(unknown)}), 400
        if request.args.get("period_type") not in (None, "annual", "pooled"):
            return jsonify({"error": "period_type must be annual or pooled"}), 400
        if "year" in request.args:
            year = request.args["year"]
            if not year.isdigit() or len(year) != 4:
                return jsonify({"error": "year must be a four-digit year"}), 400

        filters = {source: request.args[name] for name, source in ALLOWED_FILTERS.items()
                   if name in request.args}
        rows = []
        total = 0
        with data_path.open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                if any(row[column] != value for column, value in filters.items()):
                    continue
                if offset <= total < offset + limit:
                    rows.append(_typed(row))
                total += 1
        return jsonify({
            "parameters": {**{name: request.args[name] for name in ALLOWED_FILTERS if name in request.args},
                           "limit": limit, "offset": offset},
            "data": rows,
            "metadata": {"total_matching": total, "returned": len(rows),
                         "next_offset": offset + limit if offset + limit < total else None,
                         "source_file": data_path.name},
        })

    @app.get("/api/metadata/periods")
    def periods():
        return jsonify({"data": available_periods(load_profiles())})

    @app.get("/api/metadata/pipeline")
    def pipeline():
        report_path = ROOT / "data" / "reports" / "qa_summary.json"
        with report_path.open(encoding="utf-8") as source:
            return jsonify(json.load(source))

    @app.get("/api/analysis/priority-index")
    def priority_index_endpoint():
        allowed = {"period"} | {f"w_{name}" for name in COMPONENTS}
        unknown = set(request.args) - allowed
        if unknown:
            return jsonify({"error": "unknown parameters", "parameters": sorted(unknown)}), 400
        try:
            weights = {name: float(request.args.get(f"w_{name}", "1")) for name in COMPONENTS}
            result = priority_index(load_profiles(), request.args.get("period", "2019-2022"), weights)
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        return jsonify(result)

    @app.get("/api/analysis/trend")
    def trend_endpoint():
        allowed = {"state", "indicator", "start_year", "end_year"}
        unknown = set(request.args) - allowed
        if unknown:
            return jsonify({"error": "unknown parameters", "parameters": sorted(unknown)}), 400
        try:
            result = trend_analysis(
                load_long(), request.args.get("state", ""),
                request.args.get("indicator", ""),
                _integer_arg("start_year", 2015),
                _integer_arg("end_year", 2022),
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        return jsonify(result)

    @app.get("/api/analysis/trend-multi")
    def trend_multi_endpoint():
        allowed = {"states", "indicator", "start_year", "end_year"}
        unknown = set(request.args) - allowed
        if unknown:
            return jsonify({"error": "unknown parameters", "parameters": sorted(unknown)}), 400
        try:
            result = trend_many(
                load_long(), request.args.get("states", ""),
                request.args.get("indicator", ""),
                _integer_arg("start_year", 2015),
                _integer_arg("end_year", 2022),
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        return jsonify(result)

    @app.get("/api/analysis/demographic-gap")
    def demographic_gap_endpoint():
        allowed = {"state", "year", "indicator", "group_by"}
        unknown = set(request.args) - allowed
        if unknown:
            return jsonify({"error": "unknown parameters", "parameters": sorted(unknown)}), 400
        try:
            result = demographic_gap(
                load_long(), request.args.get("state", ""),
                _integer_arg("year", 0),
                request.args.get("indicator", ""), request.args.get("group_by", ""),
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        return jsonify(result)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
