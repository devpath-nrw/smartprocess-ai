"""Process metrics and latest cases."""
import pandas as pd
import streamlit as st

from client import STATUS, request
from components import STATUS_COLORS, case_table, page_heading


def category_chart(categories: dict[str, int]) -> None:
    st.subheader("Fälle nach Kategorie", anchor=False)
    if not categories:
        st.caption("Mit der ersten Analyse erscheint hier die Kategorienverteilung.")
        return
    frame = pd.DataFrame(categories.items(), columns=["Kategorie", "Fälle"])
    st.vega_lite_chart(frame, {
        "height": max(247, len(frame) * 29),
        "encoding": {
            "y": {"field": "Kategorie", "type": "nominal", "sort": "-x",
                  "axis": {"title": None, "domain": False, "ticks": False,
                           "labelPadding": 10, "labelLimit": 135, "labelColor": "#30494d", "labelFontSize": 13}},
            "x": {"field": "Fälle", "type": "quantitative", "axis": None,
                  "scale": {"domainMax": max(categories.values()) * 1.16}},
            "tooltip": [{"field": "Kategorie", "type": "nominal"}, {"field": "Fälle", "type": "quantitative"}],
        },
        "layer": [
            {"mark": {"type": "bar", "size": 17, "cornerRadiusEnd": 5, "color": "#118575"}},
            {"mark": {"type": "text", "dx": 6, "align": "left", "fontSize": 13, "color": "#14353b"},
             "encoding": {"text": {"field": "Fälle", "type": "quantitative"}}},
        ],
        "background": "#ffffff",
        "config": {"view": {"stroke": None}},
    }, width="stretch", theme=None)


def status_chart(counts: dict[str, int], total: int) -> None:
    st.subheader("Bearbeitungsstand", anchor=False)
    frame = pd.DataFrame([{"Status": label, "Vorgänge": counts.get(code, 0)}
                          for code, label in STATUS.items()])
    radius = 82
    half_height = radius + 2
    arc = {"type": "arc", "innerRadius": 60, "outerRadius": radius, "strokeWidth": 0, "padAngle": 0}
    segments = {
        "mark": arc,
        "encoding": {
            "theta": {"field": "Vorgänge", "type": "quantitative"},
            "color": {"field": "Status", "type": "nominal", "legend": None,
                      "scale": {"domain": list(STATUS.values()), "range": [STATUS_COLORS[k][0] for k in STATUS]}},
            "tooltip": [{"field": "Status", "type": "nominal"}, {"field": "Vorgänge", "type": "quantitative"}],
        },
    }
    # Draw the API total once, independently of the number of status segments.
    center = {"values": [{"total": total}]}
    empty_ring = {"data": center, "mark": {**arc, "color": "#e3eaea"}}
    st.vega_lite_chart(frame, {
        "autosize": {"type": "none", "contains": "padding"},
        "height": 2 * half_height,
        "encoding": {"y": {"value": half_height}},
        "padding": 0,
        "layer": [
            segments if total else empty_ring,
            {"data": center,
             "mark": {"type": "text", "dy": -11, "fontSize": 32, "fontWeight": 700, "color": "#14353b"},
             "encoding": {"text": {"field": "total", "type": "quantitative", "format": "d"}}},
            {"data": center,
             "mark": {"type": "text", "dy": 19, "fontSize": 14, "color": "#536970", "text": "Vorgänge"}},
        ],
        "background": "#ffffff",
        "config": {"view": {"stroke": None}},
    }, width="stretch", theme=None)
    rows = []
    for code, label in STATUS.items():
        value = counts.get(code, 0)
        share = f"{value / total:.0%}" if total else "—"
        rows.append(f'<div class="status-line"><i style="background:{STATUS_COLORS[code][0]}"></i>'
                    f'{label}<strong>{value}</strong><small>{share}</small></div>')
    st.html("".join(rows))


def dashboard() -> None:
    page_heading("Prozessübersicht", "Bearbeitungsstand und Durchlaufzeiten aller Anfragen", create=True)
    data = request("GET", "/metrics")
    duration = data["median_minutes"]
    duration_label = "—"
    if duration is not None:
        duration_label = "< 1 min" if duration < 1 else f"{duration:.1f} min".replace(".", ",")
    values = [
        ("Vorgänge gesamt", data["total"]),
        ("Offene Vorgänge", data["pending"]),
        ("Freigegeben", data["approved"]),
        ("Median bis Freigabe", duration_label),
    ]
    with st.container(key="kpis"):
        for col, key, (label, value) in zip(st.columns(4), ("total", "pending", "approved", "time"), values):
            with col.container(key=f"kpi_{key}"):
                st.metric(label, value)
    with st.container(key="chart_row"):
        left, right = st.columns([3, 2])
        with left.container(key="category_panel"):
            category_chart(data["by_category"])
        with right.container(key="status_panel"):
            status_chart(data["by_status"], data["total"])
    with st.container(key="recent"):
        st.subheader("Letzte Anfragen", anchor=False)
        cases = request("GET", "/inquiries", params={"limit": 5})
        if cases:
            case_table(cases, "recent_table")
        else:
            st.info("Erfasse unter „Neue Anfrage“ einen synthetischen Beispielfall.")
