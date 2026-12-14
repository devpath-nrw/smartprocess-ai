"""HTTP boundary shared by all Streamlit views."""
import os
from typing import Any

import httpx
import streamlit as st


def request(method: str, path: str, **kwargs: Any) -> Any:
    url = os.getenv("API_URL", "http://127.0.0.1:8017").rstrip("/") + path
    try:
        response = httpx.request(method, url, timeout=httpx.Timeout(180, connect=5), **kwargs)
    except httpx.TimeoutException:
        st.error("Die Antwort dauert länger als erwartet. Prüfe vor dem Wiederholen die Vorgangsliste.")
        st.stop()
    except httpx.RequestError:
        st.error("Die API ist nicht erreichbar. Prüfe den API-Dienst und die Einstellung API_URL.")
        st.stop()
    if response.is_error:
        detail = "Die Anfrage konnte nicht verarbeitet werden."
        try:
            message = response.json().get("detail")
            if isinstance(message, str):
                detail = message
            elif response.status_code == 422:
                detail = "Bitte prüfe die Eingaben und die erlaubten Feldlängen."
        except (ValueError, AttributeError):
            pass
        st.error(f"Fehler {response.status_code}")
        st.text(detail)
        if response.status_code == 409:
            st.button("Stand neu laden")
        st.stop()
    return response.json()


STATUS = {
    "pending_review": "Zur Prüfung",
    "needs_rework": "In Überarbeitung",
    "approved": "Freigegeben",
}
PROVIDERS = {"rules": "Regelbasiert", "ollama": "Lokales Sprachmodell"}
