"""Dash interface for the BIS 634 CDC Cognitive Decline analyses."""

from __future__ import annotations

import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from dash import Dash, Input, Output, dcc, html
from flask import request
import plotly.graph_objects as go

from app import app as server


def api_get(path: str, **parameters) -> dict:
    """Call the same service's documented Flask API over local HTTP."""
    port = os.environ.get("PORT")
    origin = f"http://127.0.0.1:{port}" if port else request.host_url.rstrip("/")
    url = origin + path
    if parameters:
        url += "?" + urlencode(parameters)
    with urlopen(url, timeout=15) as response:
        return json.load(response)


dash_app = Dash(__name__, server=server, routes_pathname_prefix="/dashboard/",
                title="Cognitive Concern to Support")

INDICATOR_OPTIONS = [
    {"label": "Subjective cognitive decline", "value": "scd_prevalence"},
    {"label": "Functional difficulty", "value": "functional_difficulty"},
    {"label": "Needs assistance", "value": "needs_assistance"},
    {"label": "Talked to a professional", "value": "talked_to_professional"},
]
WEIGHT_COMPONENTS = [
    ("scd", "SCD prevalence", "Q30",
     "Adults reporting memory loss that is happening more often or getting worse during the past 12 months.",
     "Denominator: adults in the selected age group."),
    ("function", "Functional difficulty", "Q31",
     "Cognitive concerns that interfere with social activities or household chores.",
     "Denominator: adults reporting SCD."),
    ("assistance", "Assistance need", "Q41",
     "Need for help with day-to-day activities because of memory changes.",
     "Denominator: adults reporting SCD."),
    ("discussion", "Discussion gap", "Q42",
     "Adults who have not discussed their cognitive concerns with a health-care professional (100% minus the published discussion percentage).",
     "Denominator: adults reporting SCD."),
]
YEARS = [{"label": str(year), "value": year} for year in range(2015, 2023)]
STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO",
    "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]
STATE_OPTIONS = [{"label": state, "value": state} for state in STATES]
CARD = {"padding": "1.2rem", "background": "white", "borderRadius": "12px",
        "boxShadow": "0 2px 12px #dfe6eb", "marginBottom": "1rem"}


def selector(label, control):
    return html.Div([html.Label(label, style={"fontWeight": 600}), control],
                    style={"minWidth": "180px", "flex": "1"})


def note(text):
    return html.P(text, style={"color": "#4a5a64", "fontSize": "0.93rem"})


dash_app.layout = html.Div([
    html.Header([
        html.H1("From Cognitive Concern to Support", style={"marginBottom": "0.2rem"}),
        note("State-level CDC survey indicators for public-health planning. Not a clinical screening or prediction tool."),
    ], style={"marginBottom": "1.4rem"}),
    html.Section([
        html.H2("How to use this dashboard"),
        html.Ol([
            html.Li("Start with Priority Index: choose a survey period, then adjust the four weights to see how state priorities change."),
            html.Li("Open Annual change to inspect the years actually observed for a state and indicator."),
            html.Li("Use Population comparisons to compare published estimates and confidence intervals for groups within a state and year."),
        ]),
        html.P("Read Data & limitations before interpreting the results. These state-level survey estimates support public-health planning; they do not identify individuals or predict Alzheimer’s disease."),
    ], className="user-guide"),
    dcc.Tabs([
        dcc.Tab(label="Priority Index", children=[html.Div([
            html.H2("Where might further investigation be useful?"),
            note("The index combines within-period percentile ranks. The four percentages have different denominators."),
            html.Div(selector("Survey period", dcc.Dropdown(
                id="index-period", options=[{"label": "2019–2022 pooled", "value": "2019-2022"}] +
                [{"label": str(y), "value": str(y)} for y in range(2015, 2023)],
                value="2019-2022", clearable=False)), className="period-control"),
            note("Set a weight to 0 to exclude that component; higher weights give it more influence. "
                 "The index combines percentile ranks within the selected period, not the raw percentages."),
            html.Div([
                html.Div([
                    html.Div([html.Strong(f"{label} weight"), html.Span(qid, className="weight-code")]),
                    html.P(description),
                    html.Small(denominator),
                    dcc.Slider(0, 3, 0.5, value=1, id=f"weight-{name}",
                               marks={0: "0", 1: "1", 2: "2", 3: "3"}),
                ], className="weight-card")
                for name, label, qid, description, denominator in WEIGHT_COMPONENTS
            ], className="weight-grid"),
            html.Div(id="index-context"),
            dcc.Graph(id="index-map"),
            dcc.Graph(id="index-ranking"),
        ], style=CARD)]),
        dcc.Tab(label="Annual change", children=[html.Div([
            html.H2("How have published estimates changed?"),
            html.Div([
                selector("State", dcc.Dropdown(id="trend-state", options=STATE_OPTIONS,
                                               value="CT", clearable=False)),
                selector("Indicator", dcc.Dropdown(id="trend-indicator",
                    options=INDICATOR_OPTIONS, value="scd_prevalence", clearable=False)),
                selector("First year", dcc.Dropdown(id="trend-start", options=YEARS,
                                                     value=2015, clearable=False)),
                selector("Last year", dcc.Dropdown(id="trend-end", options=YEARS,
                                                    value=2022, clearable=False)),
            ], className="controls"),
            html.Div(id="trend-context"), dcc.Graph(id="trend-chart"),
            note("Only observed annual points are plotted. Two points support a change comparison; at least three support an exploratory slope."),
        ], style=CARD)]),
        dcc.Tab(label="Population comparisons", children=[html.Div([
            html.H2("Which groups differ within a state and year?"),
            html.Div([
                selector("State", dcc.Dropdown(id="demo-state", options=STATE_OPTIONS,
                                               value="CT", clearable=False)),
                selector("Year", dcc.Dropdown(id="demo-year", options=YEARS,
                                              value=2022, clearable=False)),
                selector("Indicator", dcc.Dropdown(id="demo-indicator",
                    options=INDICATOR_OPTIONS, value="scd_prevalence", clearable=False)),
                selector("Groups", dcc.Dropdown(id="demo-group",
                    options=[{"label": "Age", "value": "age"},
                             {"label": "Sex", "value": "sex"},
                             {"label": "Race/ethnicity", "value": "race_ethnicity"}],
                    value="sex", clearable=False)),
            ], className="controls"),
            html.Div(id="demo-context"), dcc.Graph(id="demo-chart"),
            note("Compare published estimates and their confidence intervals. A percentage-point difference alone does not establish statistical significance."),
        ], style=CARD)]),
        dcc.Tab(label="Data & limitations", children=[html.Div([
            html.H2("How the data reach the charts"),
            html.Div(id="pipeline-context"),
            html.Ol([html.Li("Acquire a dated CDC hfr9-rurv Cognitive Decline snapshot."),
                     html.Li("Normalize indicators, periods, geography, strata, missingness, and confidence intervals."),
                     html.Li("Run a selected analysis through the Flask JSON API."),
                     html.Li("Render the returned results in this Dash interface.")]),
            note("SCD is self-reported, not an Alzheimer’s diagnosis. State-level patterns cannot identify or predict individual patients."),
            html.A("View API schema", href="/api/schema", target="_blank"),
        ], style=CARD)]),
    ]),
], style={"maxWidth": "1200px", "margin": "auto", "padding": "2rem",
          "fontFamily": "Arial, sans-serif", "color": "#153044"})


@dash_app.callback(Output("index-map", "figure"), Output("index-ranking", "figure"),
                   Output("index-context", "children"),
                   Input("index-period", "value"), Input("weight-scd", "value"),
                   Input("weight-function", "value"), Input("weight-assistance", "value"),
                   Input("weight-discussion", "value"))
def update_index(period, scd, function, assistance, discussion):
    if sum([scd, function, assistance, discussion]) == 0:
        return go.Figure(), go.Figure(), "Set at least one weight above zero."
    try:
        result = api_get("/api/analysis/priority-index", period=period, w_scd=scd,
                         w_function=function, w_assistance=assistance,
                         w_discussion=discussion)
    except Exception as error:
        return go.Figure(), go.Figure(), f"API request failed: {error}"
    rows = result["data"]
    mapping = go.Figure(go.Choropleth(locations=[r["state"] for r in rows],
        z=[r["score"] for r in rows], locationmode="USA-states",
        text=[r["state_name"] for r in rows], colorscale="YlOrRd",
        colorbar_title="Index"))
    mapping.update_geos(scope="usa", fitbounds="locations")
    mapping.update_layout(title="State priority index", margin=dict(l=0, r=0, t=45, b=0))
    top = rows[:15][::-1]
    ranking = go.Figure(go.Bar(x=[r["score"] for r in top],
                               y=[r["state_name"] for r in top], orientation="h",
                               marker_color="#286b8d"))
    ranking.update_layout(title="Top 15 states among available profiles",
                          xaxis_title="Weighted percentile score (0–100)",
                          margin=dict(l=130, r=30, t=50, b=50))
    meta = result["metadata"]
    context = (f"{meta['states_included']} of {meta['states_in_period']} published state profiles included. "
               f"Gray states have no score for this period. {meta['interpretation']}")
    return mapping, ranking, context


@dash_app.callback(Output("trend-chart", "figure"), Output("trend-context", "children"),
                   Input("trend-state", "value"), Input("trend-indicator", "value"),
                   Input("trend-start", "value"), Input("trend-end", "value"))
def update_trend(state, indicator, start, end):
    if start > end:
        return go.Figure(), "First year must be no later than last year."
    try:
        result = api_get("/api/analysis/trend", state=state, indicator=indicator,
                         start_year=start, end_year=end)
    except Exception as error:
        return go.Figure(), f"API request failed: {error}"
    points = result["data"]
    fig = go.Figure(go.Scatter(x=[p["year"] for p in points],
        y=[p["estimate_pct"] for p in points], mode="markers",
        error_y=dict(type="data", symmetric=False,
                     array=[p["ci_high"] - p["estimate_pct"] for p in points],
                     arrayminus=[p["estimate_pct"] - p["ci_low"] for p in points]),
        marker=dict(size=9, color="#286b8d")))
    fig.update_layout(title="Published annual estimates with confidence intervals",
                      xaxis=dict(title="Survey year", dtick=1, range=[start - 0.3, end + 0.3]),
                      yaxis=dict(title="Percentage", range=[0, 100]))
    analysis = result["analysis"]
    missing = result["metadata"]["missing_years"]
    summary = [f"{len(points)} observed years; {len(missing)} missing or suppressed years.",
               f"Classification: {analysis['classification']}."]
    if analysis["first_to_last_change_pp"] is not None:
        summary.append(f"First-to-last change: {analysis['first_to_last_change_pp']} percentage points.")
    if analysis["slope_pp_per_year"] is not None:
        summary.append(f"Exploratory slope: {analysis['slope_pp_per_year']} percentage points/year.")
    context = " ".join(summary)
    return fig, context


@dash_app.callback(Output("demo-chart", "figure"), Output("demo-context", "children"),
                   Input("demo-state", "value"), Input("demo-year", "value"),
                   Input("demo-indicator", "value"), Input("demo-group", "value"))
def update_demographic(state, year, indicator, group_by):
    try:
        result = api_get("/api/analysis/demographic-gap", state=state, year=year,
                         indicator=indicator, group_by=group_by)
    except Exception as error:
        return go.Figure(), f"API request failed: {error}"
    rows = result["data"]
    fig = go.Figure(go.Bar(x=[r["group"] for r in rows],
        y=[r["estimate_pct"] for r in rows], marker_color="#286b8d",
        error_y=dict(type="data", symmetric=False,
                     array=[r["ci_high"] - r["estimate_pct"] for r in rows],
                     arrayminus=[r["estimate_pct"] - r["ci_low"] for r in rows])))
    fig.update_layout(title="Available subgroup estimates with confidence intervals",
                      yaxis=dict(title="Percentage", range=[0, 100]))
    meta = result["metadata"]
    omitted = ", ".join(f"{r['group']} ({r['reason']})" for r in meta["groups_excluded"])
    differences = "; ".join(
        f"{r['group_1']} minus {r['group_2']}: {r['difference_pp_group_1_minus_2']:+g} percentage points"
        for r in result["comparisons"])
    context = (f"{meta['groups_available']} of {meta['groups_expected']} groups available. "
               f"{differences or 'Insufficient groups for comparison.'} "
               f"Omitted: {omitted or 'none'}.")
    return fig, context


@dash_app.callback(Output("pipeline-context", "children"), Input("pipeline-context", "id"))
def update_pipeline(_):
    try:
        report = api_get("/api/metadata/pipeline")
    except Exception as error:
        return f"API request failed: {error}"
    return html.Div([
        html.P(f"CDC dataset: {report['dataset_id']}; source snapshot: {report['raw_file']}"),
        html.P(f"Raw rows: {report['raw_rows']:,}; cleaned rows: {report['clean_rows']:,}; analysis-ready estimates: {report['analysis_ready_rows']:,}."),
        html.P(f"Missing or suppressed estimates: {report['missing_or_suppressed_rows']:,}; invalid confidence intervals: {report['invalid_confidence_intervals']}."),
    ])


if __name__ == "__main__":
    dash_app.run(debug=True, threaded=True)
