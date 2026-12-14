# Dokumentenverarbeitung und RAG

Angenommen, eine Mitarbeiterin möchte wissen, wer eine Abschlagskorrektur bearbeitet. In der Demo lädt sie `demo_data/servicehandbuch.txt` hoch und fragt „Wer prüft eine Abschlagskorrektur?“. Der Text enthält wörtlich die Antwort „Bei einer Abschlagskorrektur prüft das Abrechnungsteam die Vertragsnummer und den letzten bestätigten Zählerstand.“ Über die Fundstelle lässt sich der Wortlaut in Zeile 2 prüfen.

## Vom Upload zur Fundstelle

`upload_document` in [knowledge_routes.py](../../src/smartprocess/knowledge_routes.py) liest die Datei und reicht ihren Namen und Inhalt an `ingest` weiter. In [knowledge.py](../../src/smartprocess/knowledge.py) liefert `_passages` einen Iterator. Das Schlüsselwort `yield` gibt jeweils genau eine Passage an die aufrufende Schleife zurück. Bei der nächsten Iteration setzt die Funktion an der unterbrochenen Stelle fort. Das entspricht in Java am ehesten einem zustandsbehafteten Iterator.

| Format | Fundstelle | Besonderheit |
| --- | --- | --- |
| TXT | Zeilennummer ab 1 | Leere Zeilen werden übersprungen und zählen bei der Nummerierung mit. |
| PDF | Seitennummer ab 1 | `PdfReader` extrahiert die Textebene. Reine Scans benötigen vorab OCR. |
| CSV | Datensatznummer ab 2 | Der erste Datensatz enthält Spaltenüberschriften. Ein Feld darf in Anführungszeichen mehrere physische Zeilen umfassen. |

`parse_document` zerlegt lange Passagen in Teile von höchstens 1.200 Zeichen und ergänzt eine Abschnittsnummer. Die Nummer macht auch lange Seiten im Zusammenhang mit dem gespeicherten Text prüfbar. Die Anwendung speichert extrahierte Textsegmente. Für ein Layout-Audit eines PDFs muss das ursprüngliche Dokument separat verfügbar sein.

`ingest` berechnet einen SHA-256-Wert aus Format und Bytes. Ein eindeutiger Datenbank-Constraint auf `digest` verhindert doppelte Dokumente auch bei zwei zeitgleichen Uploads. PostgreSQL entscheidet im `INSERT ... ON CONFLICT DO NOTHING`, welcher Upload das Dokument anlegt. Die Segmente werden zusammen mit dem Dokument in derselben Transaktion gespeichert.

## Wie die Wissenssuche arbeitet

`retrieve` benutzt die deutsche PostgreSQL-Volltextkonfiguration. Diese normalisiert Wörter für den Vergleich. Die Suchwörter sind per ODER verbunden, die besten fünf passenden Abschnitte werden nach `ts_rank_cd` zurückgegeben. Dokument und Fundstelle sind schon vor jedem Modellaufruf bekannt. Die Suche funktioniert lokal. Fachsynonyme mit unterschiedlichem Wortstamm können Treffer verfehlen. Eine mögliche Erweiterung wäre ein Vergleich mit Embeddings auf einem kuratierten Satz synthetischer Fragen.

Der Regelmodus sucht einen Aussagesatz, der die inhaltlichen Begriffe der Frage abdeckt und weitere Information liefert. Bei Dauerfragen prüft er zusätzlich auf Zeitangaben. Diese wortbasierte Auswahl kann Umschreibungen übersehen. Ollama erhält nummerierte Sätze aus den gefundenen Passagen. Es gibt eine Satznummer oder bei unzureichender Information die Null zurück. Die API prüft die Nummer und übernimmt Antworttext, Dokument und Fundstelle aus derselben Quelle. In der Oberfläche steht der Antwortsatz direkt unter „Antwort“. Der vollständige Abschnitt lässt sich darunter öffnen.

`GET /knowledge/documents/{document_id}/segments/{segment_id}` lädt den gesamten gespeicherten Abschnitt erneut. Dafür müssen Dokument-ID und Segment-ID zusammenpassen. Die Prüfung dieses Zusammenhangs ist wichtig, weil eine Segment-ID aus einem anderen Dokument sonst irreführend mit der aktuellen Quelle verbunden werden könnte. Eine technisch korrekte Quellenangabe sagt noch nichts darüber aus, ob der betreffende Abschnitt die Frage fachlich beantwortet.

## Selbst prüfen

1. Starte die Anwendung im Modus `rules` und lade `servicehandbuch.txt` hoch.
2. Frage nach der Abschlagskorrektur und vergleiche die angezeigte Fundstelle mit Zeile 2.
3. Lade dieselbe Datei erneut hoch. Die Bibliothek führt dasselbe Dokument unter derselben ID.
4. Frage nach einem eindeutigen Fantasiewort wie `Xyzzyquux`. Die Antwort meldet den fehlenden Beleg.
5. Mit laufender Testdatenbank führt `python -m pytest tests/test_knowledge.py -q` auch die Tests für ungültige Satznummern, zusätzliche Modellfelder, wiederholte Fragen und die korrekte PDF-Seitenreferenz aus.

**Interviewfrage**\
Warum prüft die Anwendung nach der Pydantic-Validierung auch die Satznummer?

**Musterantwort**

Eine ganze Zahl ist formal gültig, kann aber außerhalb der aktuellen Trefferliste liegen. Erst die Bereichsprüfung stellt sicher, dass eine belegte Passage auswählbar ist. Ob sie die Frage inhaltlich beantwortet, hängt weiterhin von Suche und Auswahl ab.

## Abnahme am 14. Dezember 2026

| Prüfung | Beobachtung |
|---|---|
| Standardlauf `python -m pytest -q` | 48 bestanden. Die zwei optionalen Modelltests wurden separat ausgeführt. |
| Live-Lauf `python -m pytest -q tests/test_local_model.py` | 2 bestanden mit `RUN_LOCAL_MODEL=1`, `PROVIDER=ollama` und dem lokalen Modell `qwen2.5:1.5b`. Geprüft wurden Anfrageanalyse und eine Frage zur Lieferfrist mit erneut geladener Fundstelle. |
| Regression der Wissensansicht | Parametrisierte Streamlit-Tests prüfen für beide Provider den ersten sichtbaren Antworttext, das Ausbleiben des Frage-Echos und den Quellenverweis. Backendtests decken auch reine Fragetexte, fehlende Zeitangaben und ungültige Modellauswahlen ab. |

Beide pytest-Läufe meldeten eine Deprecation-Warnung von Starlettes TestClient zur Verwendung von HTTPX. Die Tests messen konkrete Beispiele. Eine allgemeine Aussage über die fachliche Trefferquote würde einen gesonderten Evaluationsdatensatz erfordern.
