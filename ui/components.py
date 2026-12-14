"""Shared presentation for page headers, dates and sortable inquiry lists."""
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from client import STATUS

STATUS_COLORS = {
    "pending_review": ("#297a9d", "#e7f3fa", "#1a5d7c"),
    "needs_rework": ("#e4a344", "#fff3df", "#87530a"),
    "approved": ("#078370", "#e1f5ee", "#056453"),
}


def date_label(value: str) -> str:
    local = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Berlin"))
    return local.strftime("%d.%m.%Y %H:%M")


def new_inquiry() -> None:
    st.session_state["next_page"] = "Neue Anfrage"


def page_heading(title: str, subtitle: str, *, create: bool = False) -> None:
    with st.container(key="page_heading", horizontal=True, vertical_alignment="center"):
        with st.container(key="page_title"):
            st.title(title, anchor=False)
            st.caption(subtitle)
        if create:
            st.button("Anfrage erfassen", icon=":material/add:", type="primary", on_click=new_inquiry)


def open_case(case_id: int) -> None:
    st.session_state["open_id"] = case_id
    st.session_state["next_page"] = "Vorgänge"


def case_table(items: list[dict[str, Any]], key: str) -> None:
    frame = pd.DataFrame([{
        "Aktion": "Öffnen", "Nr.": item["id"], "Betreff": item["subject"],
        "Status": STATUS[item["status"]], "Fachabteilung": item.get("department") or "Offen",
        "Erfasst": item["created_at"],
    } for item in items])
    frame["Erfasst"] = pd.to_datetime(frame["Erfasst"], utc=True, format="ISO8601").dt.tz_convert("Europe/Berlin")
    styles = {STATUS[code]: f"background-color: {bg}; color: {fg}"
              for code, (_, bg, fg) in STATUS_COLORS.items()}

    button_key = f"{key}_open"

    def open_selection() -> None:
        # The button reports the original row index even after sorting.
        open_case(items[st.session_state[button_key].row]["id"])

    st.dataframe(
        frame.style.map(styles.get, subset=["Status"]), hide_index=True, width="stretch",
        key=key, row_height=41,
        column_config={
            "Aktion": st.column_config.ButtonColumn(key=button_key, width=92, on_click=open_selection),
            "Nr.": st.column_config.NumberColumn(format="#%d", width=72),
            "Status": st.column_config.TextColumn(width=154),
            "Fachabteilung": st.column_config.TextColumn(width=186),
            "Betreff": st.column_config.TextColumn(width=315),
            "Erfasst": st.column_config.DatetimeColumn(format="DD.MM.YYYY HH:mm", width=162),
        },
    )
