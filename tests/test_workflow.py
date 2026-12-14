import json

import httpx
import pytest
from fastapi.testclient import TestClient

from smartprocess.config import get_settings
from smartprocess.providers import OllamaProvider, ProviderError, RuleProvider, profiles


@pytest.mark.parametrize(("sector", "subject", "category"), [
    ("energy", "Meine Abschlagsrechnung", "Abrechnung"),
    ("industry", "Wartung erforderlich", "Wartung"),
    ("it", "Monitor für DEMO-103", "Hardware"),
    ("administration", "Termin anfragen", "Termin"),
    ("logistics", "Offener Abholtermin", "Abholung"),
    ("service", "Bitte um Rückgabe", "Rückgabe"),
    ("energy", "Frage zum Vertrag und zum Abschlag", "Sonstiges"),
    ("energy", "Eine allgemeine Frage", "Sonstiges"),
])
def test_rule_routing(sector: str, subject: str, category: str) -> None:
    result = RuleProvider().analyze(profiles()[sector], subject, "Referenz AB-4321.")
    assert result.category == category
    assert result.reference in (subject + " Referenz AB-4321.")
    assert result.draft.startswith("Guten Tag,")
    if category == "Sonstiges":
        assert "Worum geht es" in result.draft
    else:
        assert profiles()[sector].categories[category] in result.draft


def new_case(client: TestClient) -> dict:
    response = client.post("/inquiries", json={"profile_id": "energy", "subject": "Abschlag",
                                               "message": "Bitte prüfen Sie TEST-47291."})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_review_and_aggregate(client: TestClient) -> None:
    before = client.get("/metrics").json()
    item = new_case(client)
    path = f"/inquiries/{item['id']}"
    assert item["reference"] == "TEST-47291"
    assert item["department"] == "Abrechnung"
    assert [row["action"] for row in item["history"]] == ["created", "analyzed"]
    assert item["history"][-1]["snapshot"]["draft"] == item["draft"]
    filtered = client.get("/inquiries", params={"q": "test-47291", "status": "pending_review",
                                                "department": "Abrechnung", "profile_id": "energy"})
    assert item["id"] in [row["id"] for row in filtered.json()]
    request = {"version": item["version"], "decision": "rework", "category": "Vertrag",
               "department": "Vertragsservice", "draft": "Überarbeiteter Entwurf",
               "reviewer": "Demo-Team", "note": "Fachliche Rückfrage klären."}
    reworked = client.post(path + "/review", json=request)
    assert reworked.status_code == 200
    assert reworked.json()["status"] == "needs_rework"
    assert client.post(path + "/review", json=request).status_code == 409
    request.update(version=reworked.json()["version"], decision="approve")
    approved = client.post(path + "/review", json=request)
    assert approved.status_code == 200
    assert approved.json()["approved_at"]
    assert approved.json()["status"] == "approved"
    assert client.post(path + "/analyze", json={"version": approved.json()["version"]}).status_code == 409
    history = client.get(path).json()["history"]
    assert [row["action"] for row in history] == ["created", "analyzed", "rework_requested", "approved"]
    assert history[1]["snapshot"]["category"] == "Abrechnung"
    assert history[-1]["snapshot"]["category"] == "Vertrag"
    after = client.get("/metrics").json()
    assert after["total"] == before["total"] + 1
    assert after["approved"] == before["approved"] + 1
    assert after["median_minutes"] >= 0


def test_reanalysis_and_validation(client: TestClient) -> None:
    assert client.post("/inquiries", json={"profile_id": "?", "subject": "A", "message": "B"}).status_code == 422
    assert client.post("/inquiries", json={"profile_id": "energy", "subject": " ", "message": "B"}).status_code == 422
    item = new_case(client)
    path = f"/inquiries/{item['id']}"
    review = {"version": item["version"], "decision": "rework", "category": item["category"],
              "department": item["department"], "reviewer": "Demo", "draft": "Entwurf"}
    assert client.post(path + "/review", json=review).status_code == 422
    review.update(decision="approve", category="unbekannt")
    assert client.post(path + "/review", json=review).status_code == 422
    assert client.post(path + "/analyze", json={"version": item["version"] - 1}).status_code == 409
    response = client.post(path + "/analyze", json={"version": item["version"]})
    assert response.status_code == 200
    assert response.json()["version"] == item["version"] + 1


@pytest.mark.parametrize("output", [
    "invalid json", "[]",
    json.dumps({"category": "Unbekannt", "reference": None, "reply_action": "clarify_request"}),
    json.dumps({"category": "Vertrag", "reference": "NICHT-457", "reply_action": "request_details"}),
    json.dumps({"category": "Vertrag", "reference": None, "draft": "   "}),
])
def test_invalid_model_output(monkeypatch: pytest.MonkeyPatch, output: str) -> None:
    def respond(url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"message": {"content": output}})
    monkeypatch.setattr(httpx, "post", respond)
    with pytest.raises(ProviderError, match="ungültig"):
        OllamaProvider(get_settings()).analyze(profiles()["energy"], "Vertrag", "Beispiel")


def test_failed_provider_allows_manual_review(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object) -> None:
        raise ProviderError("Zeitüberschreitung beim lokalen Modell.")
    monkeypatch.setattr(RuleProvider, "analyze", fail)
    item = new_case(client)
    assert item["status"] == "needs_rework"
    assert item["analysis_error"]
    assert item["history"][-1]["action"] == "analysis_failed"
    result = client.post(f"/inquiries/{item['id']}/review", json={
        "decision": "approve", "version": item["version"], "category": "Abrechnung",
        "department": "Abrechnung", "reviewer": "Demo", "draft": "Manueller Entwurf."})
    assert result.status_code == 200
    assert result.json()["status"] == "approved"


def test_database_text_rejects_nul_before_persistence(client: TestClient) -> None:
    response = client.post("/inquiries", json={"profile_id": "energy", "subject": "Abschlag",
                                               "message": "Test\x00nachricht"})
    assert response.status_code == 422

@pytest.mark.parametrize("action", ["Ich habe doppelt bezahlt.", "Wir erstatten morgen.", "clarify_billing"])
def test_unsuitable_reply_selection_keeps_analysis_and_discloses_fallback(client, monkeypatch, action):
    from smartprocess.main import app

    settings = get_settings().model_copy(update={"provider": "ollama"})
    app.dependency_overrides[get_settings] = lambda: settings

    def respond(url, **kwargs):
        decision = {"category": "Abrechnung", "reference": "DEMO-2026", "reply_action": action}
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"message": {"content": json.dumps(decision)}})

    monkeypatch.setattr(httpx, "post", respond)
    try:
        response = client.post("/inquiries", json={"profile_id": "energy", "subject": "Doppelte Zahlung",
                               "message": "Ich habe den Abschlag für DEMO-2026 doppelt bezahlt."})
    finally:
        app.dependency_overrides.pop(get_settings, None)
    assert response.status_code == 201
    case = response.json()
    assert (case["category"], case["department"], case["reference"]) == ("Abrechnung", "Abrechnung", "DEMO-2026")
    assert case["provider"] == "ollama" and case["status"] == "pending_review"
    assert case["history"][-1]["action"] == "analyzed_with_template"
    assert "Antwortvorlage" in case["history"][-1]["note"]
    assert "Buchungstage und Beträge" in case["draft"] and action not in case["draft"]
