# Von Java zu Python

| Aus deinem Java-Projekt | Entsprechung in SmartProcess AI | Worauf du achten solltest |
|---|---|---|
| Package und Import | `smartprocess.db`, `from sqlalchemy.orm import Session` | Python führt Modulcode beim ersten Import aus. Die Engine entsteht deshalb erst im Aufruf von `get_engine`. |
| Statisch deklarierter Rückgabetyp | `-> Engine` | Type Hints unterstützen IDEs und Analyse. Pydantic übernimmt Laufzeitvalidierung an den Eingangsgrenzen. |
| try-with-resources | `with Session(...) as session` | Der Kontextmanager schließt Ressourcen auch bei Fehlern. Fachliche Schreibvorgänge brauchen weiterhin eine Transaktionsgrenze. |
| Controller und Dependency Injection | FastAPI-Routen und `Depends(get_session)` | Die Abhängigkeit ist an der Funktionssignatur sichtbar. Tests können sie überschreiben. |
| JUnit-Setup | `@pytest.fixture` in [conftest.py](../../tests/conftest.py) | pytest injiziert anhand des Parameternamens. Code nach `yield` räumt die Ressource auf. |
| JDBC und SQL | Psycopg und SQLAlchemy | Psycopg kommuniziert mit PostgreSQL. SQLAlchemy übersetzt SQL-Ausdrücke und verwaltet Objektzustand. |

**Übung.** Übersetze den Healthcheck gedanklich in einen Spring-Controller mit Connection-Pool. Ordne im Python-Code Route, Verbindungspool und Lebensdauer der Session zu.
