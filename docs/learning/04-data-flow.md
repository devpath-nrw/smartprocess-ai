# Vom Anfrageformular zur Entscheidung

```mermaid
sequenceDiagram
    actor P as Sachbearbeitung
    participant UI as Streamlit
    participant A as FastAPI
    participant M as Analyse-Provider
    participant D as PostgreSQL
    P->>UI: Profil, Betreff und Nachricht
    UI->>A: POST /inquiries
    A->>D: Fall und Erfassung zuerst dauerhaft speichern
    A->>M: Analysiere synthetischen Text
    M-->>A: Strukturierter Vorschlag
    A->>D: Analyseergebnis und Ereignis versioniert speichern
    A-->>UI: Fall mit Version und Status
    P->>UI: Entwurf korrigieren und freigeben
    UI->>A: POST /inquiries/{id}/review mit Version
    A->>D: Entscheidung und Historie atomar speichern
    A-->>UI: Aktualisierter Fall
    UI->>A: GET /metrics
```

Der Betreff und die ursprüngliche Nachricht bilden das Material für die Analyse. Die Kategorie bestimmt über die Profilkonfiguration die vorgeschlagene Abteilung. Ein Antwortentwurf kann später geändert werden. Beim fachlichen Review muss die Person den Text deshalb mit der ursprünglichen Nachricht vergleichen können.

Bei der Freigabe übermittelt die UI die zuletzt gelesene Version. Entspricht sie dem aktuellen Fall, können geprüfte Felder, Status und Ereignis zusammen gespeichert werden. Bei einem Konflikt muss die Person auf Basis der inzwischen gespeicherten Bearbeitung neu entscheiden.

**Code lesen.** Beginne bei der Erstellroute in [routes.py](../../src/smartprocess/routes.py), folge ihr in die [Anwendungslogik](../../src/smartprocess/workflow.py) und vergleiche die Felder mit den [ORM-Modellen](../../src/smartprocess/models.py). Verfolge anschließend dieselbe ID in der Detailantwort und in den gespeicherten Ereignissen.
