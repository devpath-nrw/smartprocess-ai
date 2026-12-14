# Visuelle Abnahme von SmartProcess AI

Stand 14. Dezember 2026 · Streamlit, Microsoft Edge und lokale Docker-Dienste

## Vergleich der laufenden Anwendung

Die Bilder stammen aus Microsoft Edge. Die Demo nutzt synthetische Daten. Zwischen den Aufnahmen haben die automatisierten Tests weitere Anfragen und Dokumente angelegt. Deshalb können Anzahl, Zeitstempel und Reihenfolge variieren.

| Ansicht | Ausgangsstand | Überarbeitung |
| --- | --- | --- |
| Prozessübersicht | [Vorher](screenshots/polish/before/dashboard.png) | [Nachher](screenshots/polish/after/dashboard.png) |
| Prozessübersicht mobil | [Vorher](screenshots/polish/before/mobile.png) | [Nachher](screenshots/polish/after/mobile.png) |
| Vorgänge | [Vorher](screenshots/polish/before/cases.png) | [Nachher](screenshots/polish/after/cases.png) |
| Neue Anfrage | [Vorher](screenshots/polish/before/intake.png) | [Nachher](screenshots/polish/after/intake.png) |
| Vorgang 54 | [Vorher](screenshots/polish/before/review.png) | [Nachher](screenshots/polish/after/review.png) |
| Antwortentwurf | [Vorher](screenshots/polish/before/draft.png) | [Nachher](screenshots/polish/after/draft.png) |
| Wissenssuche | [Vorher](screenshots/polish/before/knowledge.png) | [Nachher](screenshots/polish/after/knowledge.png) |
| Dokumente | [Vorher](screenshots/polish/before/documents.png) | [Nachher](screenshots/polish/after/documents.png) |

Alle [8 Vorher-Aufnahmen](screenshots/polish/before/) und [28 Nachher-Aufnahmen](screenshots/polish/after/) stehen im Screenshot-Ordner. Weitere Aufnahmen zeigen das [mobile Menü](screenshots/polish/after/navigation-320.png), den [mobilen Entwurf](screenshots/polish/after/draft-320.png), die [Ersatzvorlage bei Vorgang 55](screenshots/polish/after/case55/review.png), die [Freigabe](screenshots/polish/after/approved.png) und die [Entscheidungshistorie](screenshots/polish/after/history.png).

## Was sich geändert hat

- Die Sidebar zeigt die Marke oben und den konfigurierten Provider samt Modell unten. Im einzelnen Vorgang stehen das tatsächlich verwendete Analyseverfahren und gegebenenfalls ein eigener Vorlagenhinweis.
- Die vier Kennzahlen, sortierten Kategoriebalken und Statusanteile basieren auf `/metrics`. Die Tabelle verwendet Berliner Ortszeit und sortiert nach Zeitwerten. Statusfarben ergänzen Textbezeichnungen. Die Prozentwerte sind einzeln gerundet.
- Filtern, Blättern, Öffnen und der alternative Auswahlweg bleiben getrennt. Beim Test der Zellenauswahl öffnete ein Sortierklick irrtümlich einen Fall. Ein eigener Button pro Zeile verhindert das. Das Dropdown liest beim Bestätigen den aktuellen Wert, damit bei identischem Betreff die richtige Nummer geöffnet wird.
- Im Formular stehen Pflichtangaben und Aktionen zusammen. Der Freigabeprozess zeigt erreichte Schritte, die aktuelle Phase und die Historie mit Entscheidung, Zeit, Bearbeiter und gespeichertem Stand.
- Die Wissenssuche trennt Frage, belegte Antwort und aufklappbare Fundstellen. Bei einer ungültigen neuen Frage verschwindet das vorige Ergebnis. Upload und Bestand stehen im Tab „Dokumente“.

## Prüfprotokoll

| Prüfung | Beobachtung |
| --- | --- |
| Standardlauf | 53 bestanden, 5 optionale Tests übersprungen |
| Gezielter Lauf mit Ollama und Edge | 7 bestanden. Enthält die 5 optionalen Tests und 2 wiederholte Regelfälle. Insgesamt 58 unterschiedliche Pytest-Fälle |
| End-to-End in Edge | Erfassung, Pflichtfeldmeldungen, erneute Analyse, Rückgabe, Freigabe, Statusfilter, Suche, Wiederöffnen, TXT-Upload, Wissenssuche und gespeicherter Quellenabschnitt erfolgreich |
| Layout | 6 Ansichten × 7 Breiten erfolgreich. Kein horizontaler Seitenüberlauf nach Abschluss des Layouts |
| Zusatzprüfungen | Mobile Navigation, leere Trefferliste, vor- und zurückblättern, aufsteigend sortieren und erste Zeile öffnen, schnelle Auswahl von #54 bei gleichem Betreff und verlängerten Entwurf ohne Speichern bearbeiten |
| Laufzeit | Ollama mit `qwen2.5:1.5b` laut API und lokaler Modellliste. PostgreSQL akzeptierte Verbindungen. Streamlit meldete `ok` |

Edge lief automatisiert mit 320, 390, 768, 900, 1280, 1440 und 1920 CSS-Pixeln Breite. Geprüft wurden Prozessübersicht, Vorgangsliste, Vorgangsdetails, Erfassung, Wissenssuche und Dokumente. Die mobile Gesamtzahl wurde mit dem API-Feld `total` verglichen. Für #54 und #55 wurde zusätzlich die Höhe der beiden Karten sowie der Platz für Text und Antwortentwurf gemessen. Bei #54 war die Referenz DEMO-2026. Bei #55 stand „Keine“ neben „Lokales Sprachmodell“. Der separate Hinweis auf die regelbasierte Vorlage war sichtbar.

Breite Tabellen lassen sich innerhalb der Tabelle seitlich bewegen. Lange einzeilige Eingaben scrollen innerhalb des Eingabefelds. Einzelne native Steuerelemente wie „Upload“ behalten Streamlits englische Beschriftung. Die Browserläufe emulieren Fenstergrößen, echte Mobilgeräte wurden nicht geprüft. Starlette meldete beim TestClient eine Deprecation-Warnung zu httpx.

## Technische Einordnung

Das Streamlit-Theme setzt Farben, Rahmen und Typografie zentral. Gemeinsam genutzte Python-Funktionen erzeugen Überschriften und Tabellen. Die CSS-Regeln verwenden benannte Container, damit sich etwa das Styling der Referenzkarte auf den richtigen Bereich beschränkt. Container Queries reagieren auf den verfügbaren Platz neben der Sidebar. CSS Grid wechselt zwischen vier und zwei Kennzahlen pro Reihe. Streamlits dynamische Feldhöhe und `field-sizing: content` passen den Entwurf bei Eingaben und Breitenwechseln an.

Ein Teil der Selektoren bezieht sich auf Streamlits Test-IDs. Bei einem Streamlit-Update sollten insbesondere Sidebar, Tabellen und Beschriftungen in Edge erneut geprüft werden. Der Sortiertest nutzt feste Klickpositionen innerhalb der Canvas-Tabelle bei 1440 Pixeln.

Die Anwendung verwendet die vorhandenen Pakete. Backend, Datenbankschema, API, Modellprompts und Retrieval blieben in dieser Etappe unverändert.

## Reproduzieren

Die Befehle setzen eine eingerichtete Windows-Umgebung mit Playwright, Microsoft Edge, lokaler Testdatenbank und laufender Demo voraus. Für die Layoutprüfung einen offenen synthetischen Vorgang mit Entwurf und ein Dokument mit der Prüffrist für den Testauftrag verwenden. Die Live-Browsertests erzeugen zusätzliche synthetische Datensätze.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:RUN_LOCAL_MODEL='1'
$env:OLLAMA_URL='http://127.0.0.1:11438'
$env:PROVIDER='ollama'
$env:RUN_BROWSER_LAYOUT='1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_customer_replies.py tests/test_local_model.py tests/test_provider_layout.py
.\.venv\Scripts\python.exe scripts/browser_check.py --output .local/polish-e2e
.\.venv\Scripts\python.exe scripts/inspect_ui.py --case-id 54 --output .local/polish-review --verify
```
