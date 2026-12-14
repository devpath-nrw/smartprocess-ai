# Testing und Datenschutz

[conftest.py](../../tests/conftest.py) öffnet für einen Test eine echte Datenbankverbindung und beginnt eine äußere Transaktion. Die Session nutzt `join_transaction_mode="create_savepoint"`. Dadurch kann der Anwendungscode Commit aufrufen, während die äußere Transaktion im Fixture am Testende zurückgerollt wird. Ein Test kann Daten vollständig lesen und schreiben, der nächste startet ohne diese Datensätze.

Das zweite Fixture ersetzt FastAPIs Session-Abhängigkeit durch diese Test-Session. Der TestClient schickt Requests durch Routing, Eingabeprüfung und Anwendungslogik. Er öffnet keinen Netzwerkport. Ergänzend führt der Compose-Weg über echte HTTP-Verbindungen und getrennte Prozesse. Die Tests setzen das migrierte PostgreSQL-Schema voraus.

Die Demo verarbeitet eigens erfundene Anfragen und Dokumente. Nur die lokale Konfiguration enthält das generierte Datenbankpasswort. Git ignoriert `.env`, der Docker-Build schließt sie ebenfalls aus. Die veröffentlichten Hostports binden an die Loopback-Adresse. Für das Löschen personenbezogener Daten oder die Freigabe im Firmennetz wäre ein eigenes Berechtigungs- und Aufbewahrungskonzept nötig. Die lokale Vorführung verwendet daher ausschließlich synthetische Eingaben.

**Übung.** Führe denselben Integrationstest zweimal aus. Suche danach den von ihm angelegten Testfall im Dashboard. Begründe das Ergebnis anhand der äußeren Transaktion.
