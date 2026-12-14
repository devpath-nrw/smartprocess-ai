"""Case intake, search, review and audit trail."""
from typing import Any

import streamlit as st

from client import PROVIDERS, STATUS, request
from components import case_table, date_label, open_case, page_heading

EXAMPLES = {
    "energy": ("Abschlag für DEMO-1042 prüfen", "Zur Vertragsnummer DEMO-1042 wurde der Abschlag zweimal berechnet. Bitte prüfen Sie meine Rechnung."),
    "industry": ("Fehler an der Presse", "Bei der Anlage DEMO-2042 kommt es nach dem Start zu einem Ausfall. Bitte prüfen Sie den Defekt."),
    "logistics": ("Lieferstatus für DEMO-3042", "Die Lieferung DEMO-3042 ist nicht angekommen. Können Sie uns den Sendungsstatus mitteilen?"),
    "administration": ("Bearbeitungsstand eines Antrags", "Unter DEMO-4042 wurde ein Antrag eingereicht. Welche Unterlagen werden noch benötigt?"),
    "service": ("Reklamation zur Bestellung", "Die Bestellung DEMO-5042 ist beschädigt eingetroffen. Bitte prüfen Sie meine Reklamation."),
    "it": ("Zugang zum Testkonto gesperrt", "Die Anmeldung im Portal schlägt fehl. Für das Testkonto DEMO-6042 benötigen wir wieder Zugriff."),
}
ACTIONS = {"created": "Erfasst", "analyzed": "Analysiert", "analysis_failed": "Analyse fehlgeschlagen",
           "analyzed_with_template": "Analyse mit Ersatzvorlage",
           "approved": "Freigegeben", "rework_requested": "Überarbeitung angefordert"}


def profiles() -> dict[str, dict[str, Any]]:
    return {profile["id"]: profile for profile in request("GET", "/profiles")}


def create_case() -> None:
    page_heading("Neue Anfrage", "Kundenanfrage erfassen und dem passenden Fachbereich zuordnen")
    configs = profiles()
    with st.container(key="intake"):
        with st.container(horizontal=True, vertical_alignment="bottom"):
            profile = st.selectbox("Geschäftsbereich", list(configs), format_func=lambda key: configs[key]["label"])
            subject_key, message_key = f"subject_{profile}", f"message_{profile}"

            def load_example() -> None:
                st.session_state[subject_key], st.session_state[message_key] = EXAMPLES[profile]

            if profile in EXAMPLES:
                st.button("Synthetisches Beispiel einsetzen", on_click=load_example)
        with st.form("create", border=False):
            subject = st.text_input("Betreff", key=subject_key, max_chars=160, placeholder="Anliegen in einem Satz")
            message = st.text_area("Anfragetext", key=message_key, max_chars=6000, height=240,
                                   placeholder="Hier den vollständigen Wortlaut der Anfrage einfügen …")
            submit = st.form_submit_button("Erfassen und analysieren", type="primary")
    if submit:
        if not subject.strip() or not message.strip():
            st.warning("Bitte fülle Betreff und Anfragetext aus.")
            return
        with st.spinner("Die Anfrage wird erfasst und analysiert …"):
            item = request("POST", "/inquiries", json={"profile_id": profile, "subject": subject, "message": message})
        st.session_state["notice"] = f"Vorgang #{item['id']} wurde erfasst."
        open_case(item["id"])
        st.rerun()


def case_list() -> None:
    configs = profiles()
    if case_id := st.session_state.get("open_id"):
        if st.button("← Zur Vorgangsliste"):
            st.session_state.pop("open_id")
            st.rerun()
        detail(request("GET", f"/inquiries/{case_id}"), configs)
        return
    page_heading("Vorgänge", "Anfragen suchen, filtern und zur Bearbeitung öffnen", create=True)
    with st.container(key="filters"):
        query = st.text_input("Vorgänge durchsuchen", max_chars=160, icon=":material/search:",
                              placeholder="Betreff, Text oder Referenz")
        cols = st.columns(3)
        profile = cols[0].selectbox("Geschäftsbereich", ["", *configs],
                                    format_func=lambda key: configs[key]["label"] if key else "Alle Bereiche")
        status = cols[1].selectbox("Status", ["", *STATUS], format_func=lambda key: STATUS.get(key, "Alle Status"))
        departments = sorted({name for key, config in configs.items() if not profile or profile == key
                              for name in config["departments"]})
        department = cols[2].selectbox("Fachabteilung", ["", *departments],
                                       format_func=lambda key: key or "Alle Abteilungen")
    filters = {"profile_id": profile, "status": status, "department": department, "q": query.strip()}
    if st.session_state.get("filters") != filters:
        st.session_state.update(filters=filters, offset=0)
    offset = st.session_state.get("offset", 0)
    params = {k: v for k, v in filters.items() if v}
    items = request("GET", "/inquiries", params={**params, "limit": 16, "offset": offset})
    with st.container(key="results"):
        if not items:
            st.info("Keine passenden Vorgänge gefunden. Ändere den Suchbegriff oder die Filter.")
        else:
            page = items[:15]
            st.caption("Über „Öffnen“ zum Vorgang wechseln oder die Auswahl unter der Tabelle nutzen.")
            case_table(page, "case_table")
            by_id = {i["id"]: i["subject"] for i in page}
            with st.container(horizontal=True, vertical_alignment="bottom"):
                chosen = st.selectbox("Vorgang zur Bearbeitung", list(by_id),
                                      format_func=lambda key: f"#{key} · {by_id[key]}")
                # Read the current selection on the button rerun. Callback arguments
                # from the previous render may still point to a different case.
                if st.button("Vorgang öffnen", type="primary"):
                    open_case(chosen)
                    st.rerun()
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button("Zurück", disabled=offset == 0):
                st.session_state["offset"] = max(0, offset - 15)
                st.rerun()
            st.caption(f"Seite {offset // 15 + 1}")
            if st.button("Weitere Vorgänge", disabled=len(items) <= 15):
                st.session_state["offset"] = offset + 15
                st.rerun()


def detail(item: dict[str, Any], configs: dict[str, dict[str, Any]]) -> None:
    case_id = item["id"]
    profile = configs[item["profile_id"]]
    page_heading(f"Vorgang #{case_id}", f"{profile['label']}  ·  {date_label(item['created_at'])}  ·  {STATUS[item['status']]}")
    current_step = 2 if item["status"] == "approved" else 1
    steps = []
    for index, label in enumerate(["Erfasst", "Fachprüfung", "Freigabe"]):
        state = "current" if index == current_step else "passed" if index < current_step else "waiting"
        marker = "✓" if index < current_step else str(index + 1)
        steps.append(f'<li class="{state}"><span>{marker}</span>{label}</li>')
    st.html('<ol class="route-steps" aria-label="Freigabeprozess">' + "".join(steps) + "</ol>")
    with st.container(key="message"):
        st.subheader("Kundenanfrage", anchor=False)
        st.text(item["subject"])
        st.text(item["message"])
    with st.container(horizontal=True, vertical_alignment="center"):
        st.subheader("Analyse und Entscheidung", anchor=False)
        if item["status"] != "approved" and st.button("Analyse erneut ausführen"):
            with st.spinner("Die Anfrage wird erneut analysiert …"):
                request("POST", f"/inquiries/{case_id}/analyze", json={"version": item["version"]})
            st.rerun()
    if item.get("analysis_error"):
        st.warning("Die automatische Analyse ist fehlgeschlagen. Du kannst den Fall manuell bearbeiten.")
        st.text(item["analysis_error"])
    last_analysis = next((entry for entry in reversed(item["history"])
                          if entry["action"].startswith("analy")), None)
    if last_analysis and last_analysis["action"] == "analyzed_with_template":
        st.info(last_analysis["note"])
    with st.container(key="facts"):
        method, reference = st.columns(2)
        with method.container(key="analysis_method"):
            st.caption("Analyseverfahren")
            st.markdown(f"**{PROVIDERS.get(item.get('provider'), 'Manuell')}**")
        with reference.container(key="analysis_reference"):
            st.caption("Extrahierte Referenz")
            st.markdown(f"**{item.get('reference') or 'Keine'}**")
    if item["status"] == "approved":
        with st.container(key="approved"):
            st.subheader("Freigegebener Entwurf", anchor=False)
            st.caption(f"{item['category']} · {item['department']}")
            st.text(item["draft"])
    else:
        render_review(item, profile)
    with st.container(key="history"):
        st.subheader("Bearbeitungshistorie", anchor=False)
        for event in reversed(item["history"]):
            action = ACTIONS.get(event["action"], event["action"])
            with st.expander(f"{action} · {date_label(event['created_at'])}"):
                st.text(f"Bearbeitet durch {event['actor']}")
                if event.get("note"):
                    st.text(event["note"])
                if event.get("snapshot"):
                    for key, label in {"category": "Kategorie", "department": "Abteilung", "draft": "Entwurf",
                                       "reference": "Referenz", "provider": "Verfahren"}.items():
                        if value := event["snapshot"].get(key):
                            st.text(f"{label} · {value}")


def render_review(item: dict[str, Any], profile: dict[str, Any]) -> None:
    case_id, version = item["id"], item["version"]
    categories, departments = list(profile["categories"]), profile["departments"]
    with st.form(f"review_{case_id}_{version}"):
        cols = st.columns(2)
        category = cols[0].selectbox("Kategorie", categories,
            index=categories.index(item["category"]) if item["category"] in categories else 0)
        department = cols[1].selectbox("Zuständige Fachabteilung", departments,
            index=departments.index(item["department"]) if item["department"] in departments else 0)
        draft = st.text_area("Antwortentwurf", item.get("draft") or "", max_chars=4000, height="content")
        st.subheader("Prüfung und Freigabe", anchor=False)
        reviewer = st.text_input("Prüfkürzel", max_chars=80, placeholder="z. B. DEMO-QA")
        note = st.text_area("Entscheidungsnotiz", max_chars=1000, help="Bei Rückgabe zur Überarbeitung erforderlich.")
        with st.container(horizontal=True):
            approve = st.form_submit_button("Freigeben", type="primary")
            rework = st.form_submit_button("Zur Überarbeitung")
    if approve or rework:
        if not reviewer.strip() or not draft.strip() or (rework and not note.strip()):
            st.warning("Prüfkürzel und Entwurf sind erforderlich. Bitte begründe eine Rückgabe in der Entscheidungsnotiz.")
            return
        request("POST", f"/inquiries/{case_id}/review", json={
            "version": version, "category": category, "department": department, "draft": draft,
            "decision": "approve" if approve else "rework", "reviewer": reviewer, "note": note,
        })
        st.session_state["notice"] = "Die Entscheidung wurde gespeichert."
        st.rerun()
