# Pydantic und Datenvalidierung

[config.py](../../src/smartprocess/config.py) definiert `Settings`. Das Feld `provider: Literal["rules", "ollama"]` beschränkt die konfigurierbaren Betriebsarten. `BaseSettings` liest Umgebungsvariablen und die lokale `.env`. Ein ungültiger Provider löst beim Erzeugen der Konfiguration einen Validierungsfehler aus. `get_settings` hält die geprüfte Konfiguration für die Lebensdauer des Prozesses bereit. Nach Änderungen an der Konfiguration wird der Dienst neu gestartet.

Unterscheide drei Prüfungen. Die Typannotation dokumentiert die Struktur. Pydantic prüft zur Laufzeit, ob ein Wert dem vereinbarten Schema entspricht. Die Fachlogik prüft, ob die Operation für diesen konkreten Vorgang erlaubt ist. Eine formal gültige Freigabe kann beispielsweise eine inzwischen überholte Bearbeitungsversion enthalten.

**Experiment.** Sende über die interaktive API-Dokumentation eine Anfrage ohne Betreff. Vergleiche die Validierungsantwort mit einer Prüfung eines bereits abgeschlossenen Vorgangs. Erkläre, weshalb ein JSON-Schema allein keinen der beiden Status eines Vorgangs kennen kann.
