# Python am Projekt lernen

Beginne in [db.py](../../src/smartprocess/db.py). Eine Funktion wird mit `def` definiert, eingerückte Blöcke bestimmen ihren Gültigkeitsbereich. `get_engine() -> Engine` beschreibt den Rückgabetyp für Leser und Typprüfer. Der Interpreter erzwingt diese Annotation beim Aufruf nicht.

`@lru_cache` umschließt die Funktion. Beim ersten Aufruf entsteht die SQLAlchemy-Engine, weitere Aufrufe im selben Prozess erhalten dieselbe Engine mit ihrem Verbindungspool. Eine Engine darf viele Anfragen bedienen. Eine Session gehört zu einem konkreten Arbeitsvorgang.

`get_session()` ist eine Generatorfunktion. Der Ausdruck `yield session` liefert die Session an FastAPI und unterbricht die Funktion. Nach der Verarbeitung setzt FastAPI sie fort. Dann schließt der `with`-Block die Session, auch bei einer Ausnahme. Das ist der Grund für die Annotation `Iterator[Session]`.

In [init_env.py](../../scripts/init_env.py) bildet `Path(__file__).resolve().parents[1]` einen Pfad relativ zum Skript. Der Dateimodus `"x"` erstellt eine neue Datei exklusiv. Ein zweiter Start führt zu `FileExistsError` und bewahrt das bereits erzeugte Passwort.

**Experiment.** Führe `python scripts/init_env.py` zweimal aus. Lies anschließend den Test in [test_health.py](../../tests/test_health.py) und verfolge, welche Funktion beim HTTP-Aufruf die Session bereitstellt.
