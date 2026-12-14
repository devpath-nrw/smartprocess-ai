"""German Streamlit workspace. Run with streamlit run ui/app.py."""
from html import escape
from pathlib import Path

import streamlit as st

from cases import case_list, create_case
from client import PROVIDERS, request
from dashboard import dashboard
from knowledge_view import knowledge

PAGES = {
    "Prozessübersicht": dashboard,
    "Vorgänge": case_list,
    "Neue Anfrage": create_case,
    "Wissensbasis": knowledge,
}

st.set_page_config(page_title="SmartProcess AI", page_icon="◈", layout="wide", initial_sidebar_state=258)
st.html(Path(__file__).with_name("theme.css"))

if next_page := st.session_state.pop("next_page", None):
    st.session_state["navigation"] = next_page
with st.sidebar:
    st.html("""
        <div class="brand"><span class="brand-mark" aria-hidden="true"></span>
            <span>SmartProcess <b>AI</b></span>
        </div>
    """)
    page = st.radio("Arbeitsbereich", list(PAGES), key="navigation",
                    width="stretch", label_visibility="collapsed")
    runtime = request("GET", "/runtime")
    mode = escape(PROVIDERS.get(runtime["provider"], runtime["provider"]))
    model = escape(runtime.get("model") or "")
    st.html(f"""
        <div class="runtime">
            <div class="runtime-label">Analyseverfahren</div>
            <div class="provider"><i aria-hidden="true">{"memory" if model else "rule"}</i>{mode}</div>
            {"<code>" + model + "</code>" if model else ""}
        </div>
        <div class="privacy"><i aria-hidden="true">shield</i>Synthetische Unternehmensdaten</div>
    """)

if notice := st.session_state.pop("notice", None):
    st.success(notice, icon=":material/check_circle:")
PAGES[page]()
