# Geschäftsprozessautomatisierung

Im Projekt hat ein Prozess einen Eingang, eine fachliche Entscheidung, eine verantwortliche Stelle und ein prüfbares Ergebnis. Eine Kategorie beschreibt den Inhalt einer Anfrage. Eine Abteilung benennt den Bearbeiterkreis. Beide Begriffe getrennt zu halten erlaubt einem Unternehmen, die Zuständigkeit für eine Kategorie anzupassen.

[workflows.json](../../src/smartprocess/workflows.json) beschreibt die Branchenprofile. Lies für ein Profil die Kategorien, Suchbegriffe und zuständigen Abteilungen. Verfolge in [providers.py](../../src/smartprocess/providers.py), wie der Offline-Provider daraus einen Vorschlag erzeugt. Wenn die Regeln angepasst werden, sind Grenzfälle besonders wichtig. Eine Nachricht kann mehrere Fachthemen in einem Satz verbinden.

Das Dashboard aggregiert gespeicherte Fälle. Ein hoher Prüfbestand ist zunächst eine Beobachtung. Gründe können hohe Eingangsmenge, wenig Personal oder viele unklare Fälle sein. Für den Median der Freigabezeiten zählen abgeschlossene Fälle. Ein langer offener Fall taucht dort erst nach seiner Freigabe auf.

**Übung.** Lege drei synthetische Anfragen in zwei Branchen an, gib eine frei und lasse zwei offen. Berechne die erwarteten Zähler von Hand und vergleiche sie mit `GET /metrics`. Benenne eine zusätzliche Kennzahl für deine Branche und ihren exakten Nenner.
