# SQLAlchemy, PostgreSQL und Alembic

[db.py](../../src/smartprocess/db.py) enthält die Basisklasse für das deklarative Mapping, den Verbindungspool und die Session-Abhängigkeit. Eine ORM-Klasse beschreibt, wie Python-Attribute auf Spalten abgebildet werden. SQL und Transaktionsisolation bleiben für konkurrierende Änderungen entscheidend.

Eine Session sammelt Objektänderungen. Ein Flush sendet sie an die Datenbank und kann eine generierte ID verfügbar machen. Erst ein Commit macht alle Änderungen der Transaktion dauerhaft. Fachlich gehören die Freigabe und ihr Historieneintrag zusammen. Ein Abbruch zwischen beiden Schreibzugriffen darf keinen freigegebenen Fall ohne Entscheidung hinterlassen.

Alembic behandelt Schemaänderungen als versionierte Schritte. [migrations/versions](../../migrations/versions) enthält die Reihenfolge. `alembic upgrade head` bringt eine Datenbank auf den aktuellen Stand. `alembic check` vergleicht ORM-Metadaten mit der angeschlossenen Datenbank. Die Datenbank muss dabei bereits auf dem neuesten Revisionsstand sein.

**Übung.** Führe `docker compose exec api alembic current` aus. Liste die Tabellen über `docker compose exec db psql -U smartprocess -d smartprocess -c "\dt"` auf. Vergleiche die Fremdschlüssel mit den Beziehungen der Modelle.

**Alternative.** SQLite erleichtert einen Einstieg ohne Server. PostgreSQL deckt hier die tatsächlichen SQL-Abfragen, Suchfunktionen und konkurrierenden Zugriffe in Entwicklung und Tests ab.
