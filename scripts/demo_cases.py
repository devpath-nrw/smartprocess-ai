"""Seed a running local demo through its HTTP API. Safe to rerun sequentially."""
import argparse

import httpx

CASES = [
    ("energy", "Doppelte Abschlagszahlung", "Bei der Rechnung DEMO-1042 wurde der Abschlag zweimal berechnet.", "approve"),
    ("industry", "Wartung der Verpackungslinie", "Für die Maschine DEMO-2002 brauchen wir kurzfristig eine Wartung.", "pending"),
    ("logistics", "Verspätete Lieferung", "Die Lieferung DEMO-3017 ist noch nicht angekommen. Bitte prüfen Sie den Sendungsstatus.", "rework"),
    ("administration", "Rückfrage zum Antrag", "Für den Antrag DEMO-4021 fehlen Unterlagen. Welche Unterlagen werden benötigt?", "approve"),
    ("service", "Reklamation einer Bestellung", "Die Bestellung DEMO-5041 ist beschädigt angekommen. Wir benötigen einen Ersatz.", "pending"),
    ("it", "Zugriff auf Testportal", "Der Zugriff auf das Portal DEMO-6012 ist gesperrt. Bitte helfen Sie bei der Anmeldung.", "pending"),
    ("energy", "Korrektur des Zählerstands", "Unser neuer Zählerstand zur Vertragsnummer DEMO-1077 beträgt 15400 kWh.", "approve"),
    ("logistics", "Transportauftrag nach Bremen", "Bitte planen Sie einen Transport für die Sendung DEMO-3071 nach Bremen.", "pending"),
]


def seed(api_url: str) -> None:
    with httpx.Client(base_url=api_url, timeout=180) as client:
        for index, (profile, title, message, decision) in enumerate(CASES, 1):
            subject = f"{title} · DEMO-P{index:02}"
            existing = client.get("/inquiries", params={"q": subject, "limit": 1})
            existing.raise_for_status()
            if any(row["subject"] == subject for row in existing.json()):
                continue
            result = client.post("/inquiries", json={"profile_id": profile, "subject": subject, "message": message})
            result.raise_for_status()
            item = result.json()
            if decision in {"approve", "rework"}:
                review = client.post(f"/inquiries/{item['id']}/review", json={
                    "version": item["version"], "decision": decision, "category": item["category"],
                    "department": item["department"], "draft": item["draft"], "reviewer": "DEMO-QA",
                    "note": "Fachlich geprüft." if decision == "approve" else "Bitte Lieferzeitpunkt ergänzen.",
                })
                review.raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8017")
    seed(parser.parse_args().api_url)
