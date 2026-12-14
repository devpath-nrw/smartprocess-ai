# FastAPI und HTTP

Der Einstieg ist [main.py](../../src/smartprocess/main.py). Der Dekorator `@app.get("/health")` registriert eine Python-Funktion für HTTP GET. `Depends(get_session)` erklärt die Ressource, die FastAPI vor dem Aufruf bereitstellt. Das Wörterbuch der Antwort wird zu JSON serialisiert.

Starte den Stack aus der README und öffne `http://localhost:8017/docs`. Führe zunächst den Healthcheck aus. Vergleiche anschließend im Schema für das Anlegen einer Anfrage Pflichtfelder und Typen mit einem tatsächlich gesendeten Request. Ein Validierungsfehler liefert HTTP 422 mit der Position des fehlerhaften Feldes. Ein gültiger Aufruf zum Anlegen liefert 201.

Die UI spricht dieselbe HTTP-Schnittstelle wie die interaktive Dokumentation. Dadurch kannst du einen Fehler auf eine Schicht eingrenzen. Funktioniert der Request in der API-Dokumentation, prüfe als Nächstes URL, Eingabefelder und Antwortverarbeitung der UI.

**Alternative.** Flask würde für denselben Dienst genügen. FastAPI liefert hier die OpenAPI-Beschreibung und die Verbindung mit Pydantic direkt mit.
