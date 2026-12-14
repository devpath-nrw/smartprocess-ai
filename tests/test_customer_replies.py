"""Run the same acceptance cases against rules and the optional real Ollama runtime."""
import os

import pytest

from smartprocess.config import get_settings
from smartprocess.main import app


@pytest.mark.parametrize("provider", ["rules", pytest.param("ollama", marks=pytest.mark.skipif(
    os.environ.get("RUN_LOCAL_MODEL") != "1", reason="Requires local Ollama"))])
@pytest.mark.parametrize(("subject", "message", "category", "department", "reference", "question"), [
    ("Doppelte Abschlagszahlung", "Der Abschlag für meinen Vertrag DEMO-2026 wurde doppelt abgebucht.",
     "Abrechnung", "Abrechnung", "DEMO-2026", "Buchungstage und Beträge"),
    ("Allgemeine Anfrage", "Guten Tag, ich habe eine allgemeine Anfrage. Können Sie mir helfen?",
     "Sonstiges", "Manuelle Triage", None, "Worum geht es bei Ihrem Anliegen"),
])
def test_customer_reply(client, provider, subject, message, category, department, reference, question):
    settings = get_settings().model_copy(update={"provider": provider})
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        response = client.post("/inquiries", json={"profile_id": "energy", "subject": subject, "message": message})
    finally:
        app.dependency_overrides.pop(get_settings, None)
    assert response.status_code == 201
    case = response.json()
    assert case["analysis_error"] is None
    assert (case["category"], case["department"], case["reference"]) == (category, department, reference)
    assert case["draft"].startswith("Guten Tag,\n\n")
    assert "Mit freundlichen Grüßen\nIhr Serviceteam" in case["draft"]
    assert question in case["draft"] and message not in case["draft"]
    if reference:
        assert reference in case["draft"]
    print(provider, subject, case["history"][-1]["action"], case["draft"], sep="\n")
