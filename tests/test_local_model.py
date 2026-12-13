"""Optional live acceptance probes. Run with RUN_LOCAL_MODEL=1 and PROVIDER=ollama."""
import os

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LOCAL_MODEL") != "1", reason="Requires a downloaded local Ollama model"
)


def test_live_inquiry_analysis(client: TestClient) -> None:
    assert client.get("/runtime").json()["provider"] == "ollama"
    profiles = client.get("/profiles").json()
    energy = next(profile for profile in profiles if "energie" in profile["label"].lower())
    result = client.post("/inquiries", json={
        "profile_id": energy["id"], "subject": "Doppelte Rechnung",
        "message": "Meine Rechnung wurde doppelt berechnet. Bitte prüfen Sie meine Rechnung für DEMO-1042.",
    })
    assert result.status_code == 201, result.text
    case = result.json()
    assert case["provider"] == "ollama"
    assert not case["analysis_error"]
    assert case["category"] in energy["categories"]
    assert case["draft"].strip()


def test_live_knowledge_citation(client: TestClient) -> None:
    content = "Die Lieferfrist der synthetischen Testanlage beträgt vier Werktage."
    upload = client.post("/knowledge/documents", files={"file": ("liefermuster.txt", content.encode(), "text/plain")})
    assert upload.is_success, upload.text
    result = client.post("/knowledge/ask", json={"question": "Wie lange ist die Lieferfrist der Testanlage?"})
    assert result.is_success, result.text
    answer = result.json()
    assert answer["mode"] == "ollama"
    assert answer["sources"]
    assert "vier" in answer["answer"].lower() or "4" in answer["answer"]
    for source in answer["sources"]:
        path = f"/knowledge/documents/{source['document_id']}/segments/{source['id']}"
        stored = client.get(path)
        assert stored.is_success
        assert stored.json()["text"] == source["text"]
