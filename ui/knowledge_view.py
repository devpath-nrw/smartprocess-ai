"""Document ingestion and source-based answers."""
import streamlit as st

from client import request
from components import page_heading


def knowledge() -> None:
    page_heading("Wissensbasis", "Dokumente verwalten und Antworten mit Fundstellen prüfen")
    docs = request("GET", "/knowledge/documents")
    search, manage = st.tabs(["Wissenssuche", "Dokumente"])
    with search:
        with st.form("question"):
            with st.container(horizontal=True, vertical_alignment="bottom"):
                question = st.text_input("Frage zum Dokumentenbestand", max_chars=800, icon=":material/search:",
                                         placeholder="Welche Prüffrist gilt?")
                submit = st.form_submit_button("Antwort suchen", type="primary")
        if submit and len(question.strip()) < 3:
            st.session_state.pop("knowledge_answer", None)
            st.warning("Bitte gib eine Frage mit mindestens drei Zeichen ein.")
        elif submit:
            st.session_state.pop("knowledge_answer", None)
            with st.spinner("Quellen werden gesucht …"):
                st.session_state["knowledge_answer"] = request("POST", "/knowledge/ask", json={"question": question})
        if result := st.session_state.get("knowledge_answer"):
            with st.container(key="answer"):
                st.subheader("Antwort", anchor=False)
                if result["mode"] == "no_match":
                    st.info(result["answer"])
                else:
                    st.text(result["answer"])
                    modes = {"extracts": "Quellenauszüge", "ollama": "Lokales Sprachmodell"}
                    st.caption(modes.get(result["mode"], result["mode"]))
            if result["sources"]:
                with st.container(key="sources"):
                    st.subheader("Quellen und Fundstellen", anchor=False)
                    for source in result["sources"]:
                        with st.expander(f"{source['filename']} · {source['locator']}"):
                            st.text(source["text"])
                            if st.button("Gespeicherte Fundstelle öffnen", key=f"source_{source['id']}"):
                                segment = request("GET", f"/knowledge/documents/{source['document_id']}/segments/{source['id']}")
                                st.text(f"{segment['filename']} · {segment['locator']}")
                                st.text(segment["text"])
        elif not docs:
            st.info("Lade unter „Dokumente“ eine synthetische Wissensquelle hoch.")
    with manage:
        with st.form("upload", clear_on_submit=True):
            file = st.file_uploader("Synthetisches PDF-, TXT- oder CSV-Dokument", type=["pdf", "txt", "csv"])
            submit_upload = st.form_submit_button("Dokument einlesen", type="primary")
        if submit_upload and file is None:
            st.warning("Bitte wähle eine Datei aus.")
        elif submit_upload:
            result = request("POST", "/knowledge/documents", files={"file": (file.name, file.getvalue(), file.type)})
            st.session_state["notice"] = f"Dokument mit {result['segment_count']} Abschnitten eingelesen."
            st.rerun()
        with st.container(key="library"):
            st.subheader("Dokumentenbestand", anchor=False)
            if docs:
                st.dataframe([{"Dokument": doc["filename"], "Abschnitte": doc["segment_count"]} for doc in docs],
                             hide_index=True, width="stretch", row_height=41)
            else:
                st.caption("Noch keine Dokumente vorhanden.")
