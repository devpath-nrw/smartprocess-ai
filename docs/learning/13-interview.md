# Technische Interviewfragen mit Musterantworten

**1. Wie erklärst du SmartProcess AI in einer Minute?**\
„Ich habe eine lokale Anwendung für wiederkehrende Serviceanfragen entwickelt. Ein Analyse-Provider schlägt Kategorie, Routing und Antworttext vor. Erst eine menschliche Entscheidung schließt den Vorgang ab. In der Demo kann ich denselben Fall mit transparenten Regeln oder einem lokalen Sprachmodell bearbeiten und anhand der Historie erklären.“

**2. Weshalb hast du einen modularen Monolithen gewählt?**\
Der Fall, seine Version und die Entscheidung gehören in dieselbe Datenbanktransaktion. Ein einzelnes Backend vereinfacht diesen Ablauf und die lokale Vorführung. Die Grenze zum Browser ist eine REST-API. Eine zusätzliche Dienstgrenze würde Netzwerkfehler und Verteilungsaufwand einführen und müsste einen konkreten Vorteil liefern.

**3. Was unterscheidet Validierung von fachlicher Korrektheit?**\
Ein Modell kann eine erlaubte Kategorie liefern und den Inhalt trotzdem falsch verstehen. Pydantic prüft die Struktur. Fachregeln prüfen etwa zulässige Kategorien, und eine Person bewertet den Inhalt. Die Tests brauchen deshalb auch mehrdeutige Fragen und fachlich falsche, formal gültige Ausgaben.

**4. Was passiert bei zwei gleichzeitig geöffneten Fallansichten?**\
Der Client übermittelt die gelesene Version bei der Entscheidung. Der Server prüft den aktuellen Zustand vor dem Schreiben. Eine veraltete Bearbeitung muss als Konflikt enden, damit sie die neuere Entscheidung nicht überschreibt. Das Frontend muss anschließend den aktuellen Stand laden.

**5. Welche Aufgabe hat die Datenbanktransaktion bei der Freigabe?**\
Fallzustand und Historieneintrag bilden eine fachliche Einheit. Werden beide in derselben Transaktion geschrieben, sieht ein späterer Leser entweder die vollständige Freigabe oder den vorherigen Zustand.

**6. Wie vergleichst du den Offline-Provider mit einem LLM?**\
Ich verwende dieselben synthetischen Eingaben und prüfe Kategorie, Referenz, Routing und Entwurf. Die Regeln eignen sich als wiederholbare Referenz. Ein LLM kann vielfältige Formulierungen verstehen und erzeugt neue Fehlerarten. Ein erfolgreicher Modellaufruf belegt die Integration. Für eine belastbare Aussage zur Erkennungsqualität brauche ich zusätzlich einen separat beschrifteten Evaluationsdatensatz.

**7. Wozu dient RAG?**\
Die Anwendung sucht zuerst passende Textstellen in ihrem Dokumentbestand. Diese Passagen bilden den Kontext für die Antwort. Die Fundstelle lässt sich anhand einer gespeicherten Quelle prüfen. Abrufqualität und Antwortqualität lassen sich separat untersuchen, indem ich zunächst die Trefferliste prüfe.

**8. Wann würdest du Embeddings ergänzen?**\
Wenn reale Suchaufgaben regelmäßig an Synonymen oder Umschreibungen scheitern, würde ich Volltextsuche und semantische Suche an identischen Fragen vergleichen. Wichtige Messgrößen wären der Anteil richtiger Fundstellen unter den ersten Treffern, Antwortlatenz und Speicherbedarf.

**9. Wozu sind zwei Testebenen nötig?**\
Ein isolierter Test für die Klassifizierung zeigt schnell, welche Eingabe eine Regel verändert. Ein Integrationstest prüft zusätzlich HTTP, Validierung, SQL und Transaktionsverhalten. Die echte Browserprüfung ergänzt Netzwerk, UI-Zustand und Darstellung.

**10. Warum ist eine einmalige lokale Freigabe keine Benutzeranmeldung?**\
Der eingegebene Prüfername dokumentiert den Demoablauf. Für nachvollziehbare Identitäten im Mehrbenutzerbetrieb müsste der Server den Prüfer aus einer authentifizierten Sitzung ableiten und die Berechtigung vor der Änderung prüfen.

**11. Was sagt die mediane Freigabezeit aus?**\
Sie beschreibt die mittlere Position in der sortierten Verteilung abgeschlossener Falllaufzeiten. Große Ausreißer verschieben sie schwächer als einen Mittelwert. Offene Vorgänge fehlen in dieser Kennzahl, deshalb zeigt das Dashboard auch den Prüfbestand.

**12. Wie würdest du einem Interviewer einen konkreten Fehler zeigen?**\
Öffne einen Fall in zwei Ansichten, entscheide in einer und versuche die veraltete Entscheidung in der zweiten. Zeige den Konflikt und die Historie. Erkläre danach den Integrationstest, der genau diese Eigenschaft absichert.
