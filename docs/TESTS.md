# Testprotokoll und Reproduktion

Stand 14. Dezember 2026 · Python 3.14.7 · PostgreSQL 15 · Microsoft Edge 159 · Qwen2.5 1.5B

## Ergebnisse

| Prüfung | Beobachtung |
| --- | --- |
| Standardlauf auf Windows | 53 bestanden, 5 optionale Fälle übersprungen |
| Modell- und Browserlauf | 7 bestanden. Enthält die 5 optionalen Fälle und 2 wiederholte Regelfälle |
| Eigenständige Installation | Frische Arbeitskopie mit `uv sync --locked` und leerer temporärer PostgreSQL-Datenbank. Migration, Schemaabgleich und 53 Standardtests bestanden |
| [Erster GitHub-Actions-Lauf](\https://github.com/devpath-nrw/smartprocess-ai/actions/runs/49280043057) | Linux mit Python 3.14.7. Migration und Schemaabgleich erfolgreich. 53 Tests bestanden, vier Ollama-Tests und ein Edge-Test übersprungen |
| Linux-Container | Die vier uv-Befehle aus dem [Workflow](../.github/workflows/ci.yml) bestanden mit einer weiteren frischen Datenbank und schreibgeschützt eingebundenen Tests |
| Schnellstart im Regelmodus | Acht Beispiele geladen. Die Beispielfrage zum Servicehandbuch lieferte den Satz aus Zeile 2. |
| End-to-End in Edge | Anfrage erfasst, Validierung ausgelöst, erneut analysiert, zur Überarbeitung zurückgegeben, freigegeben, gefiltert und wieder geöffnet. TXT hochgeladen, Frage gestellt und Fundstelle geöffnet |
| Responsive Layouts | 6 Ansichten × 7 Breiten bestanden. Der Dashboard-Test vergleicht den Gesamtwert mit der API und prüft Titelposition, zentrierten Ring und fehlende Segmentränder |
| Medien | Edge konnte das 80-sekündige H.264-Video an sieben Positionen dekodieren. Keine Audiospur. Das GIF umfasst 144 Frames und läuft 18,01 Sekunden |
| Abhängigkeiten | `uv lock --check --offline` und `uv pip check` bestanden. `uv audit --locked` meldete zum Prüfzeitpunkt für 56 Pakete keine bekannten Schwachstellen |

Die Summe beträgt **58 verschiedene Pytest-Fälle**. Die weiteren Läufe wiederholen Teile der Suite. Starlette meldete beim TestClient eine Deprecation-Warnung zur Verwendung von HTTPX.

## Standardtests

Im Projektverzeichnis mit PowerShell, Docker Compose und Python 3.14.7. Für Tests ausschließlich eine lokale Entwicklungsdatenbank verwenden. Das Initialisierungsskript erhält eine vorhandene `.env`.

```powershell
py -3.14 scripts/init_env.py
docker compose up -d --wait db
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install uv==0.13.14
.\.venv\Scripts\uv.exe sync --locked --inexact
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe check
$env:PROVIDER = "rules"
.\.venv\Scripts\python.exe -m pytest -q
```

Das [Test-Setup](../tests/conftest.py) rollt die Transaktion nach jedem Test zurück. Der Standardlauf braucht weder ein lokales Sprachmodell noch einen Browser.

## Live-Tests mit Modell und Browser

Zuerst den [Ollama-Modus](../README.md#optional-mit-lokalem-sprachmodell) starten. Die lokalen Ports sind 8017 für die API, 8517 für Streamlit und 11438 für Ollama. Microsoft Edge muss installiert sein. Playwright wird nur für die Browserläufe benötigt. Für die folgenden Befehle eine eigene PowerShell öffnen, damit die lokale Ollama-Adresse keine späteren Compose-Starts beeinflusst.

```powershell
.\.venv\Scripts\uv.exe pip install playwright==1.66.0
$env:RUN_LOCAL_MODEL = "1"
$env:OLLAMA_URL = "http://127.0.0.1:11438"
$env:PROVIDER = "ollama"
$env:RUN_BROWSER_LAYOUT = "1"
.\.venv\Scripts\python.exe -m pytest -q tests/test_customer_replies.py tests/test_local_model.py tests/test_provider_layout.py
.\.venv\Scripts\python.exe scripts/browser_check.py --output .local/e2e
```

Die Browserläufe erzeugen synthetische Datensätze in der laufenden Demo. Der separate End-to-End-Test lädt auch das für die Layoutprüfung benötigte Testdokument hoch. Die Modelltests prüfen unter anderem eine doppelte Abbuchung und eine allgemeine Anfrage. Sie testen konkrete Eigenschaften wie Kategorie, Referenz, Rückfrage und Grußformel.

### Layoutprüfung

Nach dem End-to-End-Lauf einen offenen Fall mit Entwurf wählen. Das folgende Beispiel sucht die synthetische Abschlagsanfrage des Provider-Tests. Die Prüfroutine erwartet einen ruhenden Datenbestand.

```powershell
$cases = Invoke-RestMethod "http://127.0.0.1:8017/inquiries?status=pending_review&limit=200"
$case = $cases | Where-Object { $_.subject -eq "Abnahme · Doppelte Abschlagszahlung" } | Select-Object -First 1
.\.venv\Scripts\python.exe scripts/inspect_ui.py --case-id $case.id --output .local/layout --verify
```

Die Breiten waren 320, 390, 768, 900, 1280, 1440 und 1920 CSS-Pixel. Geprüft wurden Dashboard, Vorgänge, Vorgangsdetails, Erfassung, Wissenssuche und Dokumente. Es handelt sich um Browseransichten auf einem Desktop-Rechner. Für die Portfolio-Abnahme liefen End-to-End- und Layouttest gegen separate Demo-Container mit den Portoptionen `--api` und `--url`. Der bestehende Provider-Test verwendet die reguläre lokale Oberfläche.

## Medien und Aussagekraft

Der [Film](media/smartprocess-ai.mp4) zeigt eine reale Edge-Sitzung mit lokalem Ollama. Zu Beginn enthält die getrennte Demo-Datenbank neun synthetische Anfragen. Nach dem Bearbeiten und Freigeben von Vorgang 10 sind es zehn. Die API bestätigte den Status `approved` und den bearbeiteten Antworttext. Für die Wissenssuche wurde das [Servicehandbuch](../demo_data/servicehandbuch.txt) vor der Aufnahme importiert. Die gezeigte Antwort stammt aus Zeile 2.

Browserstart und längere Modellwartezeiten wurden herausgeschnitten. Die Aufnahme dient der Funktionsdemonstration und erlaubt keine Aussage über Antwortgeschwindigkeit, Genauigkeit im Produktivbetrieb oder wirtschaftliche Einsparungen.
