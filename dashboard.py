"""Dash interface for the BIS 634 CDC Cognitive Decline analyses."""

from __future__ import annotations

import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from dash import ALL, Dash, Input, Output, ctx, dcc, html, no_update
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
CARD = {"padding": "1.5rem", "background": "white", "borderRadius": "18px",
        "boxShadow": "0 14px 38px rgba(24, 52, 69, 0.07)", "marginBottom": "1rem"}
CHART_STYLE = {"font": {"family": "Arial, sans-serif", "color": "#183449"},
               "paper_bgcolor": "#ffffff", "plot_bgcolor": "#ffffff"}


def chart_layout(fig, **kwargs):
    fig.update_layout(**CHART_STYLE, **kwargs)
    fig.update_xaxes(showgrid=True, gridcolor="#edf2f4", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#edf2f4", zeroline=False)
    return fig


def selector(label, control):
    return html.Div([html.Label(label, style={"fontWeight": 600}), control],
                    style={"minWidth": "180px", "flex": "1"})


def note(text):
    return html.P(text, style={"color": "#4a5a64", "fontSize": "0.93rem"})


dash_app.layout = html.Div([
    html.Header([
        html.Div("BIS 634  /  PUBLIC HEALTH INFORMATICS", className="eyebrow"),
        html.H1("From Cognitive Concern to Support", style={"marginBottom": "0.2rem"}),
        html.P("Explore where reported cognitive concerns, daily difficulty, assistance needs, and healthcare discussion differ across U.S. states.", className="hero-subtitle"),
        html.Div("State-level survey evidence · 2015–2022 · CDC Healthy Aging Data", className="hero-meta"),
    ], className="hero"),
    html.Section([
        html.H2("How to use this dashboard"),
        html.Ol([
            html.Li("Start with Priority Index: choose a period, adjust the weights, and click a colored state on the map or a state in the ranking to inspect its profile."),
            html.Li("Open Annual change to inspect the years actually observed for a state and indicator."),
            html.Li("Use Population comparisons to compare published estimates and confidence intervals for groups within a state and year."),
        ]),
        html.P("Read Data & limitations before interpreting the results. These state-level survey estimates support public-health planning; they do not identify individuals or predict Alzheimer’s disease."),
    ], className="user-guide"),
    html.Section([
        html.H2("Concerned about your memory?"),
        html.P("This dashboard summarizes state-level survey data and cannot assess or diagnose an individual. If you have concerns about memory or thinking, discuss them with a health-care professional."),
        html.A("Read CDC guidance on dementia symptoms", href="https://www.cdc.gov/alzheimers-dementia/signs-symptoms/index.html", target="_blank", rel="noopener noreferrer"),
    ], className="public-resource"),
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
            html.Div(id="index-context", className="result-context"),
            html.Div(id="index-sensitivity", className="result-context sensitivity-context"),
            note("Click a colored state on the map, or a state name in the ranking, to inspect its profile."),
            html.Div([
                dcc.Graph(id="index-map", className="chart-panel"),
                html.Div(id="index-ranking", className="ranking-panel chart-panel"),
            ], className="index-charts"),
            dcc.Store(id="selected-state"),
            html.Div(id="state-detail", className="state-detail", children=
                     "Select a state on the map or in the ranking to view its profile."),
            html.Div([
                html.H3(id="state-annual-title"),
                note("Annual observations are separate from the selected index period. Points appear only in survey years with a published state estimate."),
                html.Div(selector("Indicator", dcc.Dropdown(
                    id="state-annual-indicator", options=INDICATOR_OPTIONS,
                    value="scd_prevalence", clearable=False)), className="state-annual-control"),
                dcc.Graph(id="state-annual-chart", className="chart-panel"),
                html.Div(id="state-annual-context", className="result-context"),
            ], id="state-annual-panel", className="state-annual-panel", style={"display": "none"}),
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
            html.Div(id="trend-context", className="result-context"),
            dcc.Graph(id="trend-chart", className="chart-panel"),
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
            html.Div(id="demo-context", className="result-context"),
            dcc.Graph(id="demo-chart", className="chart-panel"),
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
    ], className="app-shell")


@dash_app.callback(Output("index-map", "figure"), Output("index-ranking", "children"),
                   Output("index-context", "children"), Output("index-sensitivity", "children"),
                   Input("index-period", "value"), Input("weight-scd", "value"),
                   Input("weight-function", "value"), Input("weight-assistance", "value"),
                   Input("weight-discussion", "value"))
def update_index(period, scd, function, assistance, discussion):
    if sum([scd, function, assistance, discussion]) == 0:
        return go.Figure(), [], "Set at least one weight above zero.", ""
    try:
        result = api_get("/api/analysis/priority-index", period=period, w_scd=scd,
                         w_function=function, w_assistance=assistance,
                         w_discussion=discussion)
    except Exception as error:
        return go.Figure(), [], f"API request failed: {error}", ""
    rows = result["data"]
    scored_states = {row["state"] for row in rows}
    unavailable_states = [state for state in STATES if state not in scored_states]
    mapping = go.Figure(go.Choropleth(locations=[r["state"] for r in rows],
        z=[r["score"] for r in rows], locationmode="USA-states",
        text=[r["state_name"] for r in rows], colorscale="Tealgrn",
        zmin=0, zmax=100, hovertemplate="%{text}<br>Index: %{z:.1f}<extra></extra>",
        colorbar_title="Index"))
    mapping.update_geos(scope="usa", fitbounds="locations")
    chart_layout(mapping, title="State priority index", margin=dict(l=0, r=0, t=50, b=0),
                 height=440)
    ranking = [
        html.H3("Top 15 available states"),
        html.Div([
            html.Button([
                html.Span(str(row["rank"]), className="rank-number"),
                html.Span(row["state_name"], className="rank-state"),
                html.Span(html.Span(className="rank-fill",
                                    style={"width": f"{row['score']:.1f}%"}),
                          className="rank-track"),
                html.Span(f"{row['score']:.1f}", className="rank-score"),
            ], id={"type": "ranking-state", "state": row["state"]},
               className="rank-row rank-row-review" if row["rank"] <= 10 else "rank-row",
               title=f"View {row['state_name']} profile")
            for row in rows[:15]
        ], className="ranking-rows"),
        html.P("Weighted percentile score (0–100) · click a state for details",
               className="ranking-caption"),
        html.P("Amber rows: top 10 priority for further review; this is a display rule, not a CDC risk threshold.",
               className="ranking-caption ranking-key"),
    ]
    meta = result["metadata"]
    context = [
        html.P(f"{meta['states_included']} of 51 states/DC have a complete four-indicator profile "
               f"for {period}. {meta['interpretation']}"),
        html.P(f"Data unavailable for this period: {', '.join(unavailable_states)}. "
               "Gray means no complete score; it does not mean zero cognitive concern.",
               className="coverage-note") if unavailable_states else None,
    ]
    sensitivity = meta["weight_sensitivity"]
    stability = (f"Weight sensitivity: {sensitivity['top_n_overlap']} of the top "
                 f"{sensitivity['top_n']} states also appear in the equal-weight top "
                 f"{sensitivity['top_n']} for this period.")
    if sensitivity["entered_top_n"]:
        stability += (f" Entered: {', '.join(sensitivity['entered_top_n'])}. "
                      f"Left: {', '.join(sensitivity['left_top_n'])}.")
    return mapping, ranking, context, stability


@dash_app.callback(Output("selected-state", "data"),
                   Input("index-map", "clickData"),
                   Input({"type": "ranking-state", "state": ALL}, "n_clicks"),
                   prevent_initial_call=True)
def select_state(map_click, ranking_clicks):
    trigger = ctx.triggered_id
    if trigger == "index-map" and map_click and map_click.get("points"):
        state = map_click["points"][0].get("location")
        return state if state in STATES else no_update
    if isinstance(trigger, dict) and trigger.get("type") == "ranking-state":
        state = trigger.get("state")
        return state if state in STATES and any(ranking_clicks or []) else no_update
    return no_update


@dash_app.callback(Output("state-detail", "children"),
                   Input("selected-state", "data"), Input("index-period", "value"),
                   Input("weight-scd", "value"), Input("weight-function", "value"),
                   Input("weight-assistance", "value"), Input("weight-discussion", "value"))
def update_state_detail(state, period, scd, function, assistance, discussion):
    if not state:
        return "Select a state on the map or in the ranking to view its profile."
    if state not in STATES:
        return "Select a colored state with an available score."
    if sum([scd, function, assistance, discussion]) == 0:
        return "Set at least one weight above zero to view the state profile."
    try:
        result = api_get("/api/analysis/priority-index", period=period, w_scd=scd,
                         w_function=function, w_assistance=assistance,
                         w_discussion=discussion)
    except Exception as error:
        return f"State profile request failed: {error}"
    row = next((item for item in result["data"] if item["state"] == state), None)
    if row is None:
        return html.Div([
            html.Strong(f"No complete priority score for {state} in {period}."),
            html.P("The selected period lacks a complete four-indicator profile. This is unavailable data, not a zero value or evidence of low need."),
        ], className="state-unavailable")
    medians = result["metadata"]["component_medians"]
    selected_weights = dict(zip((item[0] for item in WEIGHT_COMPONENTS),
                                (scd, function, assistance, discussion)))
    leading_component = max((item for item in WEIGHT_COMPONENTS
                             if selected_weights[item[0]] > 0),
                            key=lambda item: row["component_percentiles"][item[0]])
    metrics = [
        html.Div([
            html.Div([html.Strong(label), html.Span(qid, className="weight-code")]),
            html.Div(f"{row['component_percentages'][name]:.1f}%", className="metric-value"),
            html.Small(
                f"95% CI: {row['component_confidence_intervals'][name]['low']:.1f}–"
                f"{row['component_confidence_intervals'][name]['high']:.1f}%"
                if row["component_confidence_intervals"][name] else "95% CI: unavailable"
            ),
            html.Small(f"Scored-state median: {medians[name]:.1f}% "
                       f"({row['component_percentages'][name] - medians[name]:+.1f} percentage points)"),
            html.Small(f"Percentile rank: {row['component_percentiles'][name]:.1f} / 100 among scored states"),
            html.Small(denominator),
        ], className="metric-card")
        for name, label, qid, _description, denominator in WEIGHT_COMPONENTS
    ]
    return html.Div([
        html.Div([
            html.Div([
                html.H3(f"{row['state_name']} profile"),
                html.P(f"{period} {'pooled survey period' if result['metadata']['period_type'] == 'pooled' else 'survey year'} · State-level CDC survey estimates"),
            ]),
            html.Div([html.Strong(f"#{row['rank']}"),
                      html.Span(f" of {len(result['data'])} scored · index {row['score']:.1f}/100")],
                     className="state-rank"),
        ], className="state-detail-header"),
        html.Div("Priority for further review · Top 10 of scored states in this period",
                 className="priority-review-badge") if row["rank"] <= 10 else None,
        html.Div(metrics, className="metric-grid"),
        html.Div([
            html.H4("Suggested follow-up"),
            html.P(f"{leading_component[1]} has the highest relative percentile among the selected components. Review its population comparisons and observed annual estimates, then investigate local context before drawing conclusions."),
        ], className="state-follow-up"),
        html.P("Percentiles compare each component with other scored states in this period. "
               "The four raw percentages have different denominators and are not added directly. "
               f"The index rank is calculated for {len(result['data'])} states/DC with complete profiles, "
               "not a CDC clinical risk or healthcare-quality ranking. Top 10 is a display rule, "
               "not a CDC risk threshold. Differences from the median "
               "are descriptive and do not establish statistical significance.",
               className="state-detail-footnote"),
    ])


@dash_app.callback(Output("state-annual-panel", "style"),
                   Output("state-annual-title", "children"),
                   Output("state-annual-chart", "figure"),
                   Output("state-annual-context", "children"),
                   Input("selected-state", "data"),
                   Input("state-annual-indicator", "value"))
def update_state_annual_context(state, indicator):
    if not state or state not in STATES:
        return {"display": "none"}, "", go.Figure(), ""
    try:
        result = api_get("/api/analysis/trend", state=state, indicator=indicator,
                         start_year=2015, end_year=2022)
    except Exception as error:
        return {}, f"{state} annual context", go.Figure(), f"API request failed: {error}"
    points = result["data"]
    peers = [point for point in points if point["other_states_median_pct"] is not None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[point["year"] for point in points],
        y=[point["estimate_pct"] for point in points],
        mode="markers", name=f"{state} estimate",
        marker=dict(size=11, color="#286b8d", symbol="circle"),
        error_y=dict(type="data", symmetric=False,
                     array=[point["ci_high"] - point["estimate_pct"] for point in points],
                     arrayminus=[point["estimate_pct"] - point["ci_low"] for point in points]),
        customdata=[[point["ci_low"], point["ci_high"]] for point in points],
        hovertemplate="Year %{x}<br>State estimate %{y:.1f}%<br>95% CI %{customdata[0]:.1f}–%{customdata[1]:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[point["year"] for point in peers],
        y=[point["other_states_median_pct"] for point in peers],
        mode="markers", name="Other states/DC median",
        marker=dict(size=12, color="#9a6200", symbol="diamond"),
        customdata=[[point["other_states_count"]] for point in peers],
        hovertemplate="Year %{x}<br>Other-state median %{y:.1f}%<br>%{customdata[0]} comparison states/DC<extra></extra>"))
    if points:
        values = ([point["ci_low"] for point in points]
                  + [point["ci_high"] for point in points]
                  + [point["other_states_median_pct"] for point in peers])
        padding = max(3, (max(values) - min(values)) * 0.15)
        y_range = [max(0, min(values) - padding), min(100, max(values) + padding)]
    else:
        y_range = [0, 100]
        fig.add_annotation(text="No published annual estimate for this state and indicator",
                           x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    chart_layout(fig, height=390,
                 xaxis=dict(title="Survey year", dtick=1, range=[2014.7, 2022.3]),
                 yaxis=dict(title="Percentage", range=y_range, ticksuffix="%"),
                 legend=dict(orientation="h", y=1.1),
                 margin=dict(l=60, r=25, t=60, b=55))
    years = ", ".join(str(point["year"]) for point in points) or "none"
    context = (f"Observed years: {years}. {len(result['metadata']['missing_years'])} year(s) "
               "without a usable state estimate. Each diamond is the median of other states/DC "
               "with a usable estimate for that same year and indicator; its comparison count is "
               "shown on hover. The median is not population-weighted. No missing years are "
               "interpolated and the points are not connected. Differences are descriptive.")
    return {}, f"{state}: annual observations and same-year context", fig, context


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
        marker=dict(size=10, color="#087e83"), line=dict(color="#087e83", width=2)))
    if points:
        low = min(p["ci_low"] for p in points)
        high = max(p["ci_high"] for p in points)
        pad = max(3, (high - low) * 0.15)
        y_range = [max(0, low - pad), min(100, high + pad)]
    else:
        y_range = [0, 100]
        fig.add_annotation(text="No published estimate for this selection", x=0.5, y=0.5,
                           xref="paper", yref="paper", showarrow=False)
    chart_layout(fig, title="Published annual estimates with 95% confidence intervals",
                 height=430, xaxis=dict(title="Survey year", dtick=1, range=[start - 0.3, end + 0.3]),
                 yaxis=dict(title="Percentage", range=y_range, ticksuffix="%"))
    analysis = result["analysis"]
    missing = result["metadata"]["missing_years"]
    labels = {"exploratory_trend": "Exploratory trend", "two_point_change": "Two-point change",
              "insufficient_data": "Insufficient data for change or trend"}
    summary = [f"{len(points)} observed year(s): {', '.join(str(p['year']) for p in points) or 'none'}.",
               f"{len(missing)} missing or suppressed year(s). {labels[analysis['classification']]}."]
    if analysis["first_to_last_change_pp"] is not None:
        summary.append(f"First-to-last change: {analysis['first_to_last_change_pp']} percentage points.")
    if analysis["slope_pp_per_year"] is not None:
        summary.append(f"Exploratory slope: {analysis['slope_pp_per_year']} percentage points/year.")
    if missing:
        summary.append("No interpolation was used.")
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
    fig = go.Figure(go.Scatter(x=[r["estimate_pct"] for r in rows],
        y=[r["group"] for r in rows], mode="markers",
        marker=dict(size=12, color="#087e83"),
        error_x=dict(type="data", symmetric=False,
                     array=[r["ci_high"] - r["estimate_pct"] for r in rows],
                     arrayminus=[r["estimate_pct"] - r["ci_low"] for r in rows])))
    if not rows:
        fig.add_annotation(text="No published group estimates for this selection", x=0.5, y=0.5,
                           xref="paper", yref="paper", showarrow=False)
    if rows:
        low = min(r["ci_low"] for r in rows)
        high = max(r["ci_high"] for r in rows)
        pad = max(3, (high - low) * 0.15)
        x_range = [max(0, low - pad), min(100, high + pad)]
    else:
        x_range = [0, 100]
    chart_layout(fig, title="Available group estimates with 95% confidence intervals",
                 height=400, xaxis=dict(title="Percentage", range=x_range, ticksuffix="%"),
                 yaxis=dict(autorange="reversed"),
                 margin=dict(l=175, r=40, t=60, b=60))
    meta = result["metadata"]
    omitted = ", ".join(f"{r['group']} ({r['reason']})" for r in meta["groups_excluded"])
    differences = "; ".join(
        f"{r['group_1']} minus {r['group_2']}: {r['difference_pp_group_1_minus_2']:+g} percentage points"
        for r in result["comparisons"])
    context = (f"{meta['groups_available']} of {meta['groups_expected']} groups available. "
               f"{differences + '.' if differences else 'Insufficient groups for comparison.'} "
               f"Omitted: {omitted or 'none'}. Differences are descriptive, not significance tests.")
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
