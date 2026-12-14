# Sprachmodelle in der Anfragebearbeitung

Eine Anfrage enthält Sprache, der Workflow braucht ein typisiertes Ergebnis. Die Brücke zwischen beiden bildet [Analysis](../../src/smartprocess/providers.py) mit den Feldern `category`, `reference` und `draft`. Die Fachabteilung wird anschließend aus der konfigurierten Kategorie abgeleitet. Dadurch bleiben Zuständigkeiten beim Prozessverantwortlichen.

## Der Provider-Vertrag

`AnalysisProvider` ist ein Python-`Protocol`. Für Java-Entwickler ähnelt das einem Interface. Eine Klasse erfüllt den Vertrag durch eine passend typisierte Methode `analyze(...)`. Die Regeln und der Ollama-Adapter können ohne gemeinsame Implementierung eingesetzt werden. `get_provider()` liest die Einstellung `PROVIDER` und liefert die passende Implementierung. Das ermöglicht Tests mit einer kontrollierten Modellantwort und eine Demo ohne Modellinstallation.

## Der Aufruf eines lokalen Modells

`OllamaProvider.analyze()` sendet eine POST-Anfrage an den konfigurierten Ollama-Endpunkt `/api/chat`. `model` stammt aus `OLLAMA_MODEL`. Die Systemnachricht beschreibt Aufgabe und fachliche Grenzen. Die Benutzernachricht enthält ausschließlich die als JSON serialisierten Felder der Anfrage. Im Format-Feld erhält das Modell das von Pydantic erzeugte JSON-Schema. Die zulässigen Kategorien kommen aus dem gerade ausgewählten Branchenprofil. Temperatur null reduziert die Variation bei mehrfacher Ausführung.

Qwen liefert eine `ModelDecision` mit Kategorie, Referenz und `reply_action`. In jeder Anfrage beschränkt das Schema die Kategorien auf das gewählte Branchenprofil. Enthält die Eingabe Kennungen im Format `DEMO-2026`, erhält das Modell die tatsächlich gefundenen Kennungen zur Auswahl. Der Adapter prüft die Werte nach dem Modellaufruf erneut.

`reply_for` formuliert den Kundenbrief aus Anrede, Dank, einer fachlichen Rückfrage und Grußformel. Für eine doppelte Abschlagszahlung fragt der Service nach Buchungstagen und Beträgen. Für ein unbestimmtes Anliegen fragt er nach Thema und Unterstützungsbedarf. Die Textbausteine enthalten keine Erstattungsentscheidung oder Bearbeitungsfrist. Diese bewusste Beschränkung liefert einen verlässlichen ersten Kontakt. Die prüfende Person kann den Brief vor der Freigabe individuell ergänzen.

Ist die Modellauswahl für die ermittelte Kategorie unpassend oder fehlt sie, bleiben Kategorie, Referenz und Abteilung erhalten. Die Anwendung wählt die passende regelbasierte Rückfrage und protokolliert `analyzed_with_template`. In der Detailansicht und in der Historie ist die Ersatzvorlage sichtbar. Frühere Entwürfe bleiben lesbar. Eine erneute Analyse eines offenen Falls verwendet die aktuelle Strategie.

Wenn der Dienst ausfällt oder die Validierung scheitert, speichert [analyze_inquiry](../../src/smartprocess/workflow.py) ein Fehlerereignis mit einem kurzen öffentlichen Hinweis. Die Person kann den Fall manuell bearbeiten oder die Analyse erneut starten. Die ursprüngliche Nachricht bleibt erhalten. Der Datenbankzugriff vor dem Netzwerkaufruf wird abgeschlossen. Beim Speichern schützt ein Versionsvergleich zwischenzeitliche menschliche Änderungen.

## Alternativen und Übung

Schlüsselwortregeln liefern schnelle, wiederholbare Ergebnisse und sind für mehrdeutige Formulierungen begrenzt. Ein lokales Sprachmodell kann Absichten auch bei ungewöhnlicher Wortwahl erkennen. Es benötigt dafür Arbeitsspeicher, Rechenzeit und menschliche Kontrolle. Ein gehosteter Anbieter würde Betrieb und Hardwarebedarf verschieben und zusätzliche Fragen zu Datenübertragung und Kosten mitbringen.

Probiere dieselbe synthetische Nachricht im Regel- und Modellmodus aus. Ändere „Abschlag“ in „monatlicher Teilbetrag“. Vergleiche Kategorie, Referenz, Entwurf und Zeit bis zur Antwort. Prüfe anschließend in [test_workflow.py](../../tests/test_workflow.py), welche Modellfehler sich ohne einen laufenden Modelldienst nachstellen lassen.

## Abnahme am 14. Dezember 2026

| Synthetischer Fall | Ergebnis mit lokalem Qwen 2.5 (1,5 Milliarden Parameter) | Ergebnis mit Regeln |
|---|---|---|
| Doppelte Abschlagszahlung, Vertrag DEMO-2026 | Kategorie und Abteilung Abrechnung, Referenz DEMO-2026. Die Modellauswahl führte zur Rückfrage nach Buchungstagen und Beträgen. | Gleiche Zuordnung, Referenz und Rückfrage. |
| Allgemeine Anfrage ohne Problembeschreibung | Sonstiges, manuelle Triage, keine Referenz. Die Modellauswahl führte zur gekennzeichneten Ersatzvorlage mit der Frage nach Anliegen und Unterstützungsbedarf. | Gleiche Zuordnung und Klärungsfrage. |

Beide Entwürfe enthielten Anrede und Grußformel. Die Antworttexte stammen aus den vorgegebenen Kundenservice-Bausteinen. Die Prüfung deckt diese Beispiele und explizite Fehlerfälle ab.

- Standardlauf mit `python -m pytest -q`: 53 bestanden. Die fünf optionalen Fälle wurden separat ausgeführt.
- `tests/test_customer_replies.py` und `tests/test_local_model.py` mit aktiviertem Live-Test: sechs bestanden, davon vier echte Modellaufrufe und zwei wiederholte Regeltests. Dies umfasst auch die Wissenssuche mit gespeicherter Quelle.
- `tests/test_provider_layout.py` mit `RUN_BROWSER_LAYOUT=1`: bestanden. Bei 320, 390, 768, 900 und 1280 Pixeln lag der vollständige Text „Lokales Sprachmodell“ innerhalb der sichtbaren Karte.
- Der bestehende End-to-End-Test `scripts/browser_check.py` lief in Edge gegen die laufende Anwendung mit Exitcode 0 durch. Die Anwendung blieb im Ollama-Modus gestartet.
- Die pytest-Läufe meldeten eine Deprecation-Warnung von Starlettes TestClient zur Verwendung von HTTPX.
