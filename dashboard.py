"""Dash interface for the BIS 634 CDC Cognitive Decline analyses."""

from __future__ import annotations

import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from dash import Dash, Input, Output, ctx, dash_table, dcc, html
from flask import request
import plotly.graph_objects as go

from analysis import ANNUAL_PERIODS, STATES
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
YEARS = [{"label": str(year), "value": year} for year in range(2015, 2023)]
STATE_OPTIONS = [{"label": state, "value": state} for state in STATES]
INDEX_COMPONENTS = {
    "scd": "SCD prevalence",
    "function": "Functional difficulty",
    "assistance": "Needs assistance",
    "discussion": "Discussion gap (100 − talked to professional)",
}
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
    dcc.Tabs([
        dcc.Tab(label="Priority Index", children=[html.Div([
            html.H2("Where might further investigation be useful?"),
            note("The index combines within-period percentile ranks. The four percentages have different denominators."),
            html.Div([
                selector("Survey period", dcc.Dropdown(
                    id="index-period", options=list(ANNUAL_PERIODS),
                    value="2019", clearable=False)),
                selector("Map and ranking", dcc.RadioItems(
                    id="index-view", value="composite",
                    options=[{"label": "Priority Index", "value": "composite"}] +
                            [{"label": label, "value": key} for key, label in INDEX_COMPONENTS.items()])),
            ], className="controls"),
            html.Div([
                selector(f"{label} weight", dcc.Slider(0, 3, 0.5, value=1,
                   id=f"weight-{name}", marks={0: "0", 1: "1", 2: "2", 3: "3"}))
                  for name, label in [("scd", "SCD"), ("function", "Function"),
                                      ("assistance", "Assistance need"), ("discussion", "Discussion gap")]
            ], id="index-weights", className="controls"),
            html.Div(id="index-context"),
            dcc.Graph(id="index-map"),
            note("Gray states have no complete CDC estimates for the selected year."),
            dcc.Graph(id="index-ranking"),
            note("Q30 (SCD prevalence) uses all respondents in the age group. The other three "
                 "percentages use respondents who reported SCD."),
            note("Each row shows why a state's composite score is high or low."),
            dcc.Graph(id="index-decomposition"),
        ], style=CARD)]),
        dcc.Tab(label="Annual change", children=[html.Div([
            html.H2("How have published estimates changed?"),
            html.Div([
                html.Aside([
                    html.Button("Select all", id="trend-select"),
                    html.Button("Clear all", id="trend-clear"),
                    dcc.Checklist(id="trend-national", options=[{"label": "Show national (US) line", "value": "US"}],
                                  value=["US"]),
                    dcc.Checklist(id="trend-state", options=STATE_OPTIONS, value=STATES,
                                  labelStyle={"display": "block"}),
                ], style={"flex": "0 1 220px", "maxHeight": "70vh", "overflowY": "auto"}),
                html.Div([
                    html.Div([
                        selector("Indicator", dcc.Dropdown(id="trend-indicator",
                            options=INDICATOR_OPTIONS, value="scd_prevalence", clearable=False)),
                        selector("First year", dcc.Dropdown(id="trend-start", options=YEARS,
                                                             value=2015, clearable=False)),
                        selector("Last year", dcc.Dropdown(id="trend-end", options=YEARS,
                                                            value=2022, clearable=False)),
                    ], className="controls"),
                    html.Div(id="trend-context"), dcc.Graph(id="trend-chart"),
                    note("Lines connect observed years only; years without published estimates are skipped, not interpolated. The US line reflects only the states that fielded the module each year, so year-to-year changes may reflect changes in which states participated."),
                    html.H3("Trend summary"),
                    dcc.Store(id="trend-rows"),
                    dash_table.DataTable(id="trend-summary", columns=[
                        {"name": label, "id": key} for key, label in [
                            ("state", "Location"), ("years", "Observed years"),
                            ("change", "First-to-last change (pp)"), ("slope", "Slope (pp/year)")]],
                        sort_action="custom", sort_by=[], page_action="none",
                        style_table={"overflowX": "auto"}),
                ], style={"flex": "1 1 420px", "minWidth": 0}),
            ], style={"display": "flex", "gap": "1rem", "flexWrap": "wrap"}),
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


@dash_app.callback(Output("index-weights", "style"),
                   Input("index-view", "value"))
def index_weight_visibility(view):
    return {} if view == "composite" else {"display": "none"}


@dash_app.callback(Output("index-map", "figure"), Output("index-ranking", "figure"),
                   Output("index-decomposition", "figure"), Output("index-context", "children"),
                   Input("index-period", "value"), Input("index-view", "value"),
                   Input("weight-scd", "value"), Input("weight-function", "value"),
                   Input("weight-assistance", "value"), Input("weight-discussion", "value"))
def update_index(period, view, scd, function, assistance, discussion):
    composite = view == "composite"
    if not any((scd, function, assistance, discussion)):
        if composite:
            return go.Figure(), go.Figure(), go.Figure(), "Set at least one weight above zero."
        # No composite ordering exists at zero total weight. Request the default ordering.
        scd = function = assistance = discussion = 1
        order_note = " Heatmap rows use equal weights because all sliders are zero."
    else:
        order_note = ""
    try:
        result = api_get("/api/analysis/priority-index", period=period, w_scd=scd,
                         w_function=function, w_assistance=assistance, w_discussion=discussion)
    except Exception as error:
        return go.Figure(), go.Figure(), go.Figure(), f"API request failed: {error}"

    rows = sorted(result["data"], key=lambda row: row["rank"])
    if composite:
        title = "Composite Priority Index"
        axis = "Weighted percentile score (0–100)"
        display_rows = rows
        values = [row["score"] for row in rows]
        percentiles = [None] * len(rows)
        hover = "Index: %{value:.2f}"
    else:
        population = "respondents in the age group" if view == "scd" else "adults with SCD"
        title = f"{INDEX_COMPONENTS[view]} among {population} (%)"
        axis = f"{INDEX_COMPONENTS[view]} (%)"
        display_rows = sorted(rows, key=lambda row: (-row["component_percentages"][view], row["state"]))
        values = [row["component_percentages"][view] for row in display_rows]
        percentiles = [row["component_percentiles"][view] for row in display_rows]
        hover = "Estimate: %{value:.1f}%<br>Percentile: %{customdata:.1f}"

    names = [row["state_name"] for row in display_rows]
    mapping = go.Figure(go.Choropleth(
        locations=[row["state"] for row in display_rows], locationmode="USA-states",
        z=values, text=names, customdata=percentiles, colorscale="YlOrRd",
        colorbar_title="Index" if composite else axis,
        hovertemplate="%{text}<br>" + hover.replace("%{value", "%{z") + "<extra></extra>"))
    mapping.update_geos(scope="usa", showland=True, landcolor="#cccccc",
                        showsubunits=True, subunitcolor="white")
    mapping.update_layout(title=title, margin=dict(l=0, r=0, t=45, b=0))
    ranking = go.Figure(go.Bar(
        x=values[:15][::-1], y=names[:15][::-1], customdata=percentiles[:15][::-1],
        orientation="h", marker_color="#286b8d",
        hovertemplate="%{y}<br>" + hover.replace("%{value", "%{x") + "<extra></extra>"))
    ranking.update_layout(title=f"Top {min(15, len(rows))} · {title}", xaxis_title=axis,
                          margin=dict(l=130, r=30, t=50, b=50))

    columns = ["SCD", "Function", "Assistance", "Discussion gap"]
    decomposition = go.Figure(go.Heatmap(
        x=columns, y=[row["state_name"] for row in rows],
        z=[[row["component_percentiles"][key] for key in INDEX_COMPONENTS] for row in rows],
        customdata=[[row["component_percentages"][key] for key in INDEX_COMPONENTS] for row in rows],
        zmin=0, zmax=100, colorscale="Cividis", reversescale=True, colorbar_title="Percentile",
        hovertemplate="%{y} · %{x}<br>Percentile: %{z:.1f}<br>Estimate: %{customdata:.1f}%<extra></extra>"))
    decomposition.update_yaxes(autorange="reversed", tickmode="linear", dtick=1, automargin=True)
    decomposition.update_layout(title="Component percentiles by composite rank",
                                height=160 + 25 * len(rows))
    context = (f"{len(rows)} of {len(STATES)} states and DC combined have complete profiles. "
               "Gray = no complete profile for this period, not 'no problem'. "
               + result["metadata"]["interpretation"] + order_note)
    return mapping, ranking, decomposition, context


@dash_app.callback(Output("trend-state", "value"), Input("trend-select", "n_clicks"),
                   Input("trend-clear", "n_clicks"), prevent_initial_call=True)
def select_trend_states(_select, _clear):
    return STATES if ctx.triggered_id == "trend-select" else []


@dash_app.callback(Output("trend-summary", "data"), Input("trend-rows", "data"),
                   Input("trend-summary", "sort_by"))
def sort_trend_summary(rows, sort_by):
    rows = rows or []
    national = [row for row in rows if row["state"] == "US"]
    states = [row for row in rows if row["state"] != "US"]
    if sort_by:
        key = sort_by[0]["column_id"]
        valid = [row for row in states if row[key] is not None]
        missing = [row for row in states if row[key] is None]
        states = sorted(valid, key=lambda row: row[key], reverse=sort_by[0]["direction"] == "desc") + missing
    return national + states


@dash_app.callback(Output("trend-chart", "figure"), Output("trend-context", "children"),
                   Output("trend-rows", "data"),
                   Input("trend-state", "value"), Input("trend-indicator", "value"),
                   Input("trend-start", "value"), Input("trend-end", "value"),
                   Input("trend-national", "value"))
def update_trend(states, indicator, start, end, national):
    fig = go.Figure()
    if start > end:
        return fig, "First year must be no later than last year.", []
    states = states or []
    selected = states + (["US"] if national else [])
    if not selected:
        return fig, "Select at least one state or the national line.", []
    try:
        batch = api_get("/api/analysis/trend-multi", states=",".join(selected),
                        indicator=indicator, start_year=start, end_year=end)
    except Exception as error:
        return fig, f"API request failed: {error}", []
    crowded = len(states) > 8
    colors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#332288", "#882255"]
    summary = []
    for index, state in enumerate(selected):
        result = batch["data"][state]
        analysis = result["analysis"]
        summary.append({"state": state, "years": result["metadata"]["observations_used"],
                        "change": analysis["first_to_last_change_pp"], "slope": analysis["slope_pp_per_year"]})
        points = result["data"]
        is_us = state == "US"
        name = result["metadata"]["location_name"]
        details = [[p["ci_low"], p["ci_high"], p.get("states_reporting")] for p in points]
        hover = name + "<br>Year: %{x}<br>Estimate: %{y:.1f}%<br>95% CI: %{customdata[0]:.1f}–%{customdata[1]:.1f}%"
        if is_us:
            hover += "<br>US estimate, based on %{customdata[2]} participating states"
        fig.add_trace(go.Scatter(
            x=[p["year"] for p in points], y=[p["estimate_pct"] for p in points],
            customdata=details, name=state, mode="lines+markers", connectgaps=True,
            opacity=0.3 if crowded and not is_us else 1,
            line=dict(color="#202833" if is_us else ("#777777" if crowded else colors[index]),
                      width=4 if is_us else (1 if crowded else 2), dash="dash" if is_us else "solid"),
            hovertemplate=hover + "<extra></extra>"))
    fig.update_layout(title="Published annual estimates", xaxis=dict(title="Survey year", dtick=1),
                      showlegend=not crowded, yaxis_title="Estimate (%)")
    return fig, "", summary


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
