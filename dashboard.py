"""Dash interface for the BIS 634 CDC Cognitive Decline analyses."""

from __future__ import annotations

import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from dash import ALL, Dash, Input, Output, ctx, dash_table, dcc, html, no_update
from flask import request
import plotly.graph_objects as go

from analysis import STATES, load_profiles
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
STATE_OPTIONS = [{"label": state, "value": state} for state in STATES]
STATE_NAMES = {row["locationabbr"]: row["locationdesc"] for row in load_profiles()}
STATE_SEARCH_OPTIONS = [
    {"label": f"{STATE_NAMES.get(state, state)} ({state})", "value": state}
    for state in STATES
]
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


def component_profile_figure(row: dict, medians: dict, weights: dict) -> go.Figure:
    """Show each index component's percentile distance from the period median."""
    labels = [label for _name, label, _qid, _description, _denominator in WEIGHT_COMPONENTS]
    names = [name for name, _label, _qid, _description, _denominator in WEIGHT_COMPONENTS]
    details = []
    for name, _label, qid, _description, denominator in WEIGHT_COMPONENTS:
        interval = row["component_confidence_intervals"][name]
        ci_text = (f"{interval['low']:.1f}–{interval['high']:.1f}%"
                   if interval else "Unavailable")
        details.append([qid, row["component_percentiles"][name],
                        row["component_percentages"][name], ci_text,
                        medians[name], denominator.removeprefix("Denominator: "),
                        weights[name]])
    fig = go.Figure()
    deltas = [row["component_percentiles"][name] - 50 for name in names]
    fig.add_trace(go.Bar(
        x=deltas, y=labels, orientation="h", showlegend=False,
        marker=dict(color=["#8c969c" if weights[name] == 0 else
                           ("#286b8d" if delta >= 0 else "#b26d22")
                           for name, delta in zip(names, deltas)]),
        text=[f"{delta:+.1f}" for delta in deltas],
        textposition="outside", cliponaxis=False,
        customdata=details,
        hovertemplate=("%{y} (%{customdata[0]})<br>State percentile: %{customdata[1]:.1f}/100"
                       "<br>Difference from median: %{x:+.1f} percentile points"
                       "<br>Published estimate: %{customdata[2]:.1f}%"
                       "<br>95% CI: %{customdata[3]}"
                       "<br>Scored-state median estimate: %{customdata[4]:.1f}%"
                       "<br>Denominator: %{customdata[5]}"
                       "<br>Selected weight: %{customdata[6]}<extra></extra>")))
    chart_layout(fig, height=255,
                 margin=dict(l=175, r=45, t=20, b=50),
                 xaxis=dict(title="Percentile points relative to period median",
                            range=[-58, 58], dtick=25, zeroline=True,
                            zerolinecolor="#526a78", zerolinewidth=2),
                 yaxis=dict(categoryorder="array", categoryarray=list(reversed(labels))))
    return fig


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
            html.Li("Start with Priority Index: choose a period, adjust the weights, then search for a state or click it on the map or ranking to inspect its profile."),
            html.Li("Open Annual change to compare states with the US estimate. Use Clear all to focus on a few states."),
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
            html.Div(selector("Find a state", dcc.Dropdown(
                id="index-state-search", options=STATE_SEARCH_OPTIONS,
                placeholder="Search by state name or abbreviation", searchable=True,
                clearable=True)), className="period-control"),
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
            html.P("Higher index score → higher priority for further review in this period. "
                   "This is an exploratory ranking, not a clinical risk measure.",
                   className="priority-meaning"),
            note("Search for a state, click it on the map, or select its name in the ranking to inspect its profile."),
            html.Div([
                dcc.Graph(id="index-map", className="chart-panel"),
                html.Div(id="index-ranking", className="ranking-panel chart-panel"),
            ], className="index-charts"),
            html.Div(id="state-detail", className="state-detail", children=
                     "Search or select a state to view its profile."),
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
                ], className="trend-sidebar"),
                html.Div([
                    html.Div([
                        selector("Indicator", dcc.Dropdown(id="trend-indicator",
                            options=INDICATOR_OPTIONS, value="scd_prevalence", clearable=False)),
                        selector("First year", dcc.Dropdown(id="trend-start", options=YEARS,
                                                             value=2015, clearable=False)),
                        selector("Last year", dcc.Dropdown(id="trend-end", options=YEARS,
                                                            value=2022, clearable=False)),
                    ], className="controls"),
                    html.Div(id="trend-context", className="result-context"), dcc.Graph(id="trend-chart", className="chart-panel"),
                    note("Lines connect observed years only; years without published estimates are skipped, not interpolated. The US line reflects only the states that fielded the module each year, so year-to-year changes may reflect changes in which states participated."),
                    html.H3("Trend summary"),
                    dcc.Store(id="trend-rows"),
                    dash_table.DataTable(id="trend-summary", columns=[
                        {"name": label, "id": key} for key, label in [
                            ("state", "Location"), ("years", "Observed years"),
                            ("missing", "Missing years"), ("classification", "Result type"),
                            ("change", "First-to-last change (pp)"), ("slope", "Slope (pp/year)")]],
                        sort_action="custom", sort_by=[], page_action="none",
                        style_table={"overflowX": "auto"},
                        style_header={"backgroundColor": "#eaf4f4", "fontWeight": "bold"},
                        style_cell={"fontFamily": "Arial, sans-serif", "color": "#183449", "padding": "8px"}),
                    html.Small("* suppressed by CDC (sample too small or unreliable); other missing years were not published."),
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
            html.Div(id="demo-context", className="result-context"),
            html.Div(dcc.Graph(id="demo-chart", className="chart-panel", style={"minWidth": "600px"}),
                     style={"overflowX": "auto"}),
            html.Div(id="demo-comparisons"),
            note("Each estimate is the percentage within that group, so values do not add up to 100%. A difference in points does not by itself establish statistical significance."),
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


@dash_app.callback(Output("index-state-search", "value"),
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
                   Input("index-state-search", "value"), Input("index-period", "value"),
                   Input("weight-scd", "value"), Input("weight-function", "value"),
                   Input("weight-assistance", "value"), Input("weight-discussion", "value"))
def update_state_detail(state, period, scd, function, assistance, discussion):
    if not state:
        return "Search or select a state to view its profile."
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
    metrics = [
        html.Div([
            html.Div([html.Strong(label), html.Span(qid, className="weight-code")]),
            html.Div(f"{row['component_percentages'][name]:.1f}%", className="metric-value"),
            html.Small(
                f"95% CI: {row['component_confidence_intervals'][name]['low']:.1f}–"
                f"{row['component_confidence_intervals'][name]['high']:.1f}%"
                if row["component_confidence_intervals"][name] else "95% CI: unavailable"
            ),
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
            html.H4("Which components are above or below the period median?"),
            html.Div([
                html.Span("Above median", className="component-key-above"),
                html.Span("Below median", className="component-key-below"),
                html.Span("Weight 0 (excluded from score)", className="component-key-excluded"),
            ], className="component-key"),
            dcc.Graph(figure=component_profile_figure(row, medians, selected_weights),
                      config={"displayModeBar": False}),
            html.P("Bars show how many percentile points this state is above (+) or below (−) "
                   "the median of scored states in this period. Colors do not show change over time. "
                   "Gray bars have weight 0 and do not affect the index. Hover for the raw "
                   "estimate, 95% interval, denominator, and selected weight. "
                   "The four raw percentages use different denominators.",
                   className="state-detail-footnote"),
        ], className="state-components"),
        html.P(f"Index rank compares {len(result['data'])} states/DC with complete data in this period. "
               "The four raw percentages have different denominators; this exploratory index "
               "is not a CDC clinical risk or healthcare-quality score. Top 10 is a display rule, "
               "not a risk threshold. Differences from the median are descriptive.",
               className="state-detail-footnote"),
    ])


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
    classifications = {"exploratory_trend": "Trend (3+ years)",
                       "two_point_change": "Two-point change",
                       "insufficient_data": "Insufficient data"}
    summary = []
    for index, state in enumerate(selected):
        result = batch["data"][state]
        analysis = result["analysis"]
        missing = [str(item["year"]) + ("*" if item["reason"] == "suppressed_unreliable" else "")
                   for item in result["metadata"]["missing_years"]]
        summary.append({"state": state, "years": result["metadata"]["observations_used"],
                        "missing": ", ".join(missing) or "—",
                        "classification": classifications[analysis["classification"]],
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
            error_y=dict(type="data", symmetric=False,
                         array=[p["ci_high"] - p["estimate_pct"] for p in points],
                         arrayminus=[p["estimate_pct"] - p["ci_low"] for p in points],
                         visible=not crowded),
            opacity=0.3 if crowded and not is_us else 1,
            line=dict(color="#202833" if is_us else ("#777777" if crowded else colors[index]),
                      width=4 if is_us else (1 if crowded else 2), dash="dash" if is_us else "solid"),
            hovertemplate=hover + "<extra></extra>"))
    chart_layout(fig, height=430, title="Published annual estimates", xaxis=dict(title="Survey year", dtick=1),
                      showlegend=not crowded, yaxis=dict(title="Estimate (%)", ticksuffix="%"))
    return fig, "", summary


@dash_app.callback(Output("demo-chart", "figure"), Output("demo-context", "children"),
                   Output("demo-comparisons", "children"),
                   Input("demo-state", "value"), Input("demo-year", "value"),
                   Input("demo-indicator", "value"), Input("demo-group", "value"))
def update_demographic(state, year, indicator, group_by):
    try:
        result = api_get("/api/analysis/demographic-gap", state=state, year=year,
                         indicator=indicator, group_by=group_by)
    except Exception as error:
        return go.Figure(), f"API request failed: {error}", None
    meta = result["metadata"]
    groups = meta["group_order"]
    positions = {group: index for index, group in enumerate(groups)}
    fig = go.Figure()
    for row in result["data"]:
        y = positions[row["group"]]
        fig.add_trace(go.Scatter(x=[row["ci_low"], row["ci_high"]], y=[y, y],
                                 mode="lines", line=dict(color="#087e83", width=2),
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[row["estimate_pct"]], y=[y], mode="markers",
                                 marker=dict(size=12, color="#087e83"),
                                 customdata=[[row["group"], row["ci_low"], row["ci_high"]]],
                                 hovertemplate="%{customdata[0]}<br>Estimate: %{x:.1f}%"
                                               "<br>95% CI: %{customdata[1]:.1f}–%{customdata[2]:.1f}%<extra></extra>"))
    reasons = {"suppressed_unreliable": "Suppressed — sample too small or unreliable",
               "no_data_available": "Not published by CDC", "not_published": "Not published by CDC",
               "available_no_confidence_interval": "Confidence interval unavailable"}
    for row in meta["groups_excluded"]:
        reason = reasons.get(row["reason"], row["reason"].replace("_", " "))
        fig.add_annotation(xref="paper", x=0.02, xanchor="left", y=positions[row["group"]],
                           text=f"<i>{reason}</i>", showarrow=False,
                           bgcolor="rgba(255,255,255,0.88)", font=dict(color="#606970"))
    reference = result["reference"]
    bounds = list(result["data"])
    if reference:
        bounds.append(reference)
        fig.add_vrect(exclude_empty_subplots=False, x0=reference["ci_low"], x1=reference["ci_high"],
                      fillcolor="#dce9ee", opacity=0.65, line_width=0, layer="below")
        fig.add_vline(exclude_empty_subplots=False, x=reference["estimate_pct"], line_dash="dash", line_color="#37586a",
                      annotation_text=f"State overall: {reference['estimate_pct']:.1f}%",
                      annotation_position="top", annotation_yshift=8)
    x_range = [0, 100]
    if bounds:
        low = min(row["ci_low"] for row in bounds)
        high = max(row["ci_high"] for row in bounds)
        pad = max(3, (high - low) * 0.15)
        x_range = [max(0, low - pad), min(100, high + pad)]
    chart_layout(fig, title="Group estimates with 95% confidence intervals", showlegend=False,
                 height=230 + 45 * len(groups), xaxis=dict(title="Percentage", range=x_range, ticksuffix="%"),
                 yaxis=dict(tickmode="array", tickvals=list(range(len(groups))), ticktext=groups,
                            range=[len(groups) - 0.5, -0.5]),
                 margin=dict(l=175, r=40, t=90, b=60))
    coverage = f"{meta['groups_available']} of {meta['groups_expected']} groups"
    if not result["comparisons"]:
        return fig, html.Strong(f"Only {coverage} have a published estimate — group comparison is not possible for this selection."), None
    table = dash_table.DataTable(columns=[
        {"name": "First group", "id": "group_1"}, {"name": "Second group", "id": "group_2"},
        {"name": "First minus second (percentage points)", "id": "difference_pp_group_1_minus_2"}],
        data=result["comparisons"], style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#eaf4f4", "fontWeight": "bold"},
        style_cell={"fontFamily": "Arial, sans-serif", "padding": "8px", "textAlign": "left"})
    return fig, f"{coverage} have a published estimate.", table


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
