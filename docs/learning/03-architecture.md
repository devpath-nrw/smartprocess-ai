# Architektur und Abhängigkeiten

Folge beim Lesen einem Benutzerklick. [ui/app.py](../../ui/app.py) hält den Darstellungszustand und sendet HTTP. [main.py](../../src/smartprocess/main.py) erzeugt die FastAPI-Anwendung. [routes.py](../../src/smartprocess/routes.py) stellt die Fallbearbeitung bereit, [knowledge_routes.py](../../src/smartprocess/knowledge_routes.py) die Dokument- und Wissensfunktionen. Der API-Vertrag ist im laufenden System unter `/docs` einsehbar.

Die Geschäftsregeln gelten für jeden Client. Die API prüft Status und Bearbeitungsversion auch dann, wenn ein anderer Client direkt per HTTP entscheidet. Eine ausgeblendete Schaltfläche verbessert die Bedienung, ersetzt diese Prüfung jedoch nicht.

Der modulare Monolith erleichtert gemeinsame Transaktionen zwischen Fall und Bearbeitungsereignis. Streamlit und API laufen als separate Prozesse. PostgreSQL ist ein Infrastruktur-Dienst, das lokale Sprachmodell lässt sich über ein Compose-Profil ergänzen. Der Offline-Provider erlaubt denselben Geschäftsprozess auf Geräten ohne geladenes Modell.

**Alternative.** Ein einzelnes Streamlit-Skript könnte direkt auf PostgreSQL zugreifen. Dann würden andere Clients eine zweite Implementierung der Geschäftsregeln benötigen. Ein eigener Dienst pro Modul würde sich erst lohnen, wenn unabhängige Skalierung oder unterschiedliche Betriebsverantwortung dies rechtfertigen.

**Übung.** Zeichne für einen Providerwechsel ein, welche Komponenten neue Eingaben erhalten. Erkläre, weshalb die Datenbankverbindung und die Streamlit-Formulare auch danach denselben Zweck erfüllen.
