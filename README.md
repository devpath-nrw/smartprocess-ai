# SmartProcess AI

**Von der Kundenanfrage zur geprüften Antwort** · Intelligent Business Process Automation

![Python 3.14.7](https://img.shields.io/badge/Python-3.14.7-28577C?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST-047568?logo=fastapi&logoColor=white)
![PostgreSQL 15](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql&logoColor=white)
![Ollama mit Qwen](https://img.shields.io/badge/Ollama-Qwen2.5-183B40?logo=ollama&logoColor=white)
[![GitHub Actions](\https://github.com/devpath-nrw/smartprocess-ai/actions/workflows/ci.yml/badge.svg?branch=main)](\https://github.com/devpath-nrw/smartprocess-ai/actions/workflows/ci.yml)
[![58 Tests lokal bestanden](https://img.shields.io/badge/pytest-58_lokal_bestanden-087864?logo=pytest&logoColor=white)](docs/TESTS.md)

Ein Kunde meldet eine doppelte Abbuchung. SmartProcess AI erkennt die Vertragsreferenz, ordnet den Vorgang der Abrechnung zu und schlägt eine Rückfrage zu Buchungstagen und Beträgen vor. Eine Fachkraft bearbeitet den Entwurf und entscheidet über die Freigabe. Die Entscheidung bleibt im Vorgang nachvollziehbar.

Die deutschsprachige Anwendung läuft lokal mit **Regeln oder einem Sprachmodell**. Beide Betriebsarten kommen ohne kostenpflichtigen API-Schlüssel aus.

**[Demo herunterladen · 80 s · MP4 ohne Ton](docs/media/smartprocess-ai.mp4?raw=true)** &nbsp;·&nbsp; [Lokal starten](#schnellstart) &nbsp;·&nbsp; [Architektur](#architektur) &nbsp;·&nbsp; [Tests](#tests)

[![18 Sekunden aus der Edge-Demo mit Anfrage, Prüfung, Freigabe und Quellenansicht](docs/media/workflow.gif)](docs/media/smartprocess-ai.mp4?raw=true)

Die Aufnahme zeigt den tatsächlich ausgeführten Fall `DEMO-2026` mit Qwen und synthetischen Daten. Wartezeiten sind gekürzt. Im Video beginnt die Analyse bei etwa 00:17, die Freigabe bei 00:44 und die Wissenssuche bei 00:58.

## Funktionen

| Aufgabe | Umsetzung |
| --- | --- |
| Anfragen zuordnen | Sechs Profile für Energie, Industrie, Logistik, Verwaltung, Kundenservice und IT bestimmen Kategorien und zuständige Abteilungen. |
| Antworten vorbereiten | Die Anwendung validiert die Modellentscheidung und formuliert den Entwurf mit geprüften Textbausteinen. Wenn eine Modellaktion ungeeignet ist, dokumentiert der Verlauf die Ersatzvorlage. |
| Fachlich prüfen | Bearbeiter können Kategorie, Abteilung und Text anpassen, freigeben oder begründet zurückgeben. Eine Versionsprüfung schützt vor konkurrierenden Änderungen. |
| Wissen belegen | Die Suche liefert einen Satz aus einem PDF-, TXT- oder CSV-Dokument mit Dateiname und Fundstelle. Die gespeicherte Passage lässt sich separat öffnen. |
| Prozesse verfolgen | Filter, Suche und Sortierung führen zum Fall. Das Dashboard zeigt offene und freigegebene Vorgänge, Kategorien und den Median der Zeit bis zur Freigabe. |

## Fünf Ansichten aus der Demo

[![Prozessübersicht mit neun synthetischen Vorgängen vor der Erfassung](docs/media/dashboard.png)](docs/media/dashboard.png)

| 1 · Anfrage erfassen | 2 · Klassifizierung und Antwort prüfen |
| --- | --- |
| [![Eingabe der doppelten Abbuchung](docs/media/inquiry.png)](docs/media/inquiry.png) | [![Lokales Modell, Referenz, Abteilung und Entwurf](docs/media/analysis.png)](docs/media/analysis.png) |
| **3 · Entscheidung dokumentieren** | **4 · Antwort an der Quelle prüfen** |
| [![Bearbeiteter Entwurf mit Prüfkürzel und Entscheidungsnotiz](docs/media/review.png)](docs/media/review.png) | [![Antwort mit aufgeklappter Fundstelle im Servicehandbuch](docs/media/knowledge.png)](docs/media/knowledge.png) |

## Schnellstart

Voraussetzungen sind Docker mit Compose und Python 3.14. Die Beispiele verwenden PowerShell im Projektverzeichnis. Unter Linux oder macOS ersetzt `python3.14` den Aufruf `py -3.14`.

```powershell
py -3.14 scripts/init_env.py
docker compose build api
docker compose up -d --wait db api ui
docker compose exec -T api python scripts/demo_cases.py --api-url http://127.0.0.1:8000
```

Der letzte Befehl lädt acht synthetische Beispiele. Das Initialisierungsskript erzeugt eine lokale `.env` mit zufälligem Datenbankpasswort. Eine bestehende Datei bleibt erhalten. API und UI nutzen dasselbe Image in getrennten Containern.

**[Dashboard öffnen](http://localhost:8517)** · [Interaktive API-Dokumentation](http://localhost:8017/docs) · [Aktiver Provider](http://localhost:8017/runtime)

1. Öffne **Neue Anfrage** und setze das synthetische Beispiel für Energieversorgung ein. Wähle **Erfassen und analysieren**.
2. Prüfe Referenz und Entwurf. Ergänze ein fiktives Prüfkürzel und gib die Antwort frei. Die Historie zeigt die Entscheidung. Es wird keine E-Mail versendet.
3. Lade unter **Wissensbasis → Dokumente** das [Servicehandbuch](demo_data/servicehandbuch.txt) hoch. Frage in der Wissenssuche „Was prüft das Abrechnungsteam bei einer Abschlagskorrektur?“ und vergleiche die Antwort mit Zeile 2.

### Optional mit lokalem Sprachmodell

Der Standardmodus nutzt Regeln. Für den im Video gezeigten Modellbetrieb wird Qwen einmalig heruntergeladen.

```powershell
docker compose --profile ai up -d ollama
docker compose exec ollama ollama pull qwen2.5:1.5b
$env:PROVIDER = "ollama"
docker compose --profile ai up -d --wait api ui
Invoke-RestMethod http://localhost:8017/runtime
```

Zurück zum Regelbetrieb geht es mit `$env:PROVIDER = "rules"` und `docker compose up -d --wait api ui`. Zum Pausieren aller Dienste verwende `docker compose --profile ai stop`. Datenbank und Modelle bleiben in getrennten Docker-Volumes erhalten.

## Architektur

```mermaid
flowchart TD
    User["Fachkraft"] --> UI["Streamlit · deutsche Oberfläche"]
    UI -->|HTTP| API["FastAPI · Pydantic"]
    API --> Flow["Vorgänge und Freigabe"]
    API --> Search["Dokumente und Wissenssuche"]
    API --> Metrics["Prozesskennzahlen"]
    Flow --> Rules["Regeln und Antwortbausteine"]
    Flow -->|optionale Modellentscheidung| LLM["Ollama · Qwen2.5"]
    Search -->|optionale Satzauswahl| LLM
    Flow -->|SQLAlchemy| PG[("PostgreSQL 15")]
    Search -->|Volltextsuche| PG
    Metrics -->|Aggregation| PG
```

**Analyse und Zuständigkeit**

Der [Provider](src/smartprocess/providers.py) liefert strukturiert Kategorie, Referenz und Antwortaktion. Pydantic prüft die Struktur. Der Code prüft die Kategorie gegen das [Branchenprofil](src/smartprocess/workflows.json) und gleicht eine Modellreferenz mit der Anfrage ab. Die [Fallbearbeitung](src/smartprocess/workflow.py) ermittelt die Abteilung und speichert Änderungen zusammen mit dem zugehörigen Ereignis.

**Wissenssuche mit Belegen**

Die [extraktive RAG-Pipeline](src/smartprocess/knowledge.py) sucht per deutscher PostgreSQL-Volltextsuche bis zu fünf Passagen. Regeln oder Qwen wählen einen vorhandenen Satz aus. Die API verknüpft ihn mit der Fundstelle. Bei unzureichender Evidenz kann die Suche eine Antwort ablehnen.

| Ebene | Technologien |
| --- | --- |
| Oberfläche | Streamlit, Pandas, Vega-Lite, CSS |
| Backend | Python 3.14, FastAPI, Pydantic, HTTPX |
| Persistenz | PostgreSQL, SQLAlchemy, Psycopg, Alembic |
| Dokumente und KI | pypdf, PostgreSQL-Volltextsuche, Ollama, Qwen2.5 1.5B |
| Entwicklung | uv, Docker Compose, Pytest, Playwright, GitHub Actions |

## Tests

Am 14. Dezember 2026 bestanden **58 unterschiedliche Pytest-Fälle**. Der Standardlauf deckte 53 Fälle ab. Die fünf optionalen Fälle mit echtem Modell oder Edge bestanden im separaten Lauf. Zusätzlich durchlief Edge den Geschäftsprozess und prüfte sechs Ansichten in sieben Fensterbreiten.

Im [ersten GitHub-Actions-Lauf](\https://github.com/devpath-nrw/smartprocess-ai/actions/runs/49280043057) auf Linux mit Python 3.14.7 bestanden **53 Tests**. Der Runner übersprang fünf optionale Fälle, davon vier mit Ollama und einen mit Edge. Der Workflow läuft bei Push und Pull Request.

[Prüfprotokoll und Testbefehle](docs/TESTS.md) · [Quellcode der Tests](tests/) · [Technische Lernnotizen](docs/learning/README.md)

## Einsatzgrenzen

- Die Demo ist für synthetische Daten ausgelegt. Prüfkürzel sind frei eingegeben. Für echte Kundendaten fehlen unter anderem Anmeldung, Rollenprüfung und ein Löschkonzept.
- Das Modell kann Anfragen falsch zuordnen oder einen unpassenden Beleg auswählen. Die fachliche Verantwortung bleibt beim Menschen. Die Tests messen keine allgemeine Klassifikationsgenauigkeit.
- Die Volltextsuche ist wortbasiert. PDF-Dateien benötigen extrahierbaren Text, TXT und CSV eine UTF-8-Kodierung. Das Uploadlimit beträgt 2 MiB pro Datei, für PDF gelten maximal 80 Seiten.
- Die Demo dokumentiert interne Freigaben. Sie hat keine Verbindung zu Kundenkonten, Zahlungsverkehr oder E-Mail-Versand.
