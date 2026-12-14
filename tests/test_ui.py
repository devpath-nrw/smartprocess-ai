"""Exercise Streamlit reruns and widget validation against a controlled API."""
from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "ui" / "app.py"


@pytest.fixture
def workspace(monkeypatch):
    def respond(method, url, **kwargs):
        path = httpx.URL(url).path
        data = {
            "/runtime": {"provider": "rules", "model": None},
            "/metrics": {"total": 0, "pending": 0, "approved": 0, "median_minutes": None,
                         "by_status": {}, "by_category": {}},
            "/profiles": [{"id": "energy", "label": "Energieversorgung",
                           "categories": {"Abrechnung": "Abrechnung"}, "departments": ["Abrechnung"]}],
            "/inquiries": [], "/knowledge/documents": [],
        }
        return httpx.Response(200, json=data[path])
    monkeypatch.setattr(httpx, "request", respond)
    return AppTest.from_file(str(APP), default_timeout=60).run()


def test_dashboard_and_intake(workspace):
    app = workspace
    assert not app.exception
    assert [metric.value for metric in app.metric][:3] == ["0", "0", "0"]
    app.radio(key="navigation").set_value("Neue Anfrage").run()
    next(b for b in app.button if b.label == "Erfassen und analysieren").click().run()
    assert app.warning
    next(b for b in app.button if b.label == "Synthetisches Beispiel einsetzen").click().run()
    assert "DEMO-1042" in app.text_area[0].value
    assert not app.exception


def test_filters_and_empty_knowledge(workspace):
    app = workspace
    app.radio(key="navigation").set_value("Vorgänge").run()
    app.text_input[0].set_value("DEMO-1042").run()
    assert app.info
    app.radio(key="navigation").set_value("Wissensbasis").run()
    next(b for b in app.button if b.label == "Antwort suchen").click().run()
    assert app.warning
    assert not app.exception

@pytest.mark.parametrize("mode", ["extracts", "ollama"])
def test_knowledge_displays_answer_before_evidence_without_echo(workspace, monkeypatch, mode):
    question = "Wer prüft die Abschlagskorrektur?"
    fact = "Das Abrechnungsteam prüft die Abschlagskorrektur."
    source = {"id": 5, "document_id": 2, "filename": "Dienstanweisung.txt",
              "locator": "Zeile 2", "text": fact}
    original_request = httpx.request

    def respond(method, url, **kwargs):
        if httpx.URL(url).path == "/knowledge/ask":
            assert kwargs["json"] == {"question": question}
            return httpx.Response(200, json={"answer": fact, "mode": mode, "sources": [source]})
        return original_request(method, url, **kwargs)

    monkeypatch.setattr(httpx, "request", respond)
    app = workspace.radio(key="navigation").set_value("Wissensbasis").run()
    app.text_input[0].set_value(question)
    next(button for button in app.button if button.label == "Antwort suchen").click().run()
    assert not app.exception
    assert app.text[0].value == fact
    assert question not in [element.value for element in app.text]
    assert app.expander[0].label == "Dienstanweisung.txt · Zeile 2"
