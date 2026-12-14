# Human-in-the-Loop und Historie

Der Antwortentwurf ist ein Vorschlag. Die prüfende Person kann ihn zusammen mit Kategorie und Routing bearbeiten. Eine Freigabe beendet den internen Ablauf, eine Rückgabe löst Überarbeitung aus. Der Fall speichert den aktuellen Arbeitsstand. Die zeitlich geordneten Ereignisse machen frühere Vorschläge und Entscheidungen nachvollziehbar.

Warum beides speichern? Nur den aktuellen Text zu behalten macht ältere Modellfehler unsichtbar. Ausschließlich aus allen Ereignissen zu lesen macht eine einfache Vorgangsliste aufwendiger. Das Projekt hält den aktuellen Fall und die zugehörigen Ereignisse in PostgreSQL und aktualisiert sie gemeinsam.

**Praxisversuch.** Öffne einen synthetischen Fall in zwei Browserfenstern. Gib ihn im ersten Fenster frei. Versuche anschließend im zweiten Fenster mit dem alten Stand zu entscheiden. Lade den Fall neu und vergleiche Versionsstand und Historie. Untersuche danach den Integrationstest für konkurrierende oder veraltete Bearbeitungen.

**Grenze der Demo.** Die eingegebene Prüfperson ist eine synthetische Rollenangabe. Eine spätere Unternehmensversion müsste die Identität aus der Anmeldung ableiten und Freigaberechte serverseitig kontrollieren.
