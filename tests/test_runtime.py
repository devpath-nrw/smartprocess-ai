from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from smartprocess.db import get_session
from smartprocess.main import app


def test_runtime_only_exposes_display_fields() -> None:
    result = TestClient(app).get("/runtime").json()
    assert set(result) == {"provider", "model"}
    assert result["provider"] in {"rules", "ollama"}


def test_readiness_handles_offline_database() -> None:
    def unavailable() -> None:
        raise OperationalError("private query", None, RuntimeError("private diagnostic"))

    app.dependency_overrides[get_session] = unavailable
    try:
        result = TestClient(app).get("/health")
        assert result.status_code == 503
        assert "private" not in result.text
    finally:
        app.dependency_overrides.pop(get_session)
