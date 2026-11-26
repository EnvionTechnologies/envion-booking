### Envion Booking - Testdokumentation 

Datum: 26.11.2026

## Release Verfikation – Version 1.0

Im Rahmen der Vorbereitung der erstmaligen Veröffentlichung wurde die Installierbarkeit des Projekts außerhalb der ursprünglichen Entwicklungsumgebung überprüft.

Hierfür wurde ein lokaler Git-Clone erstellt und eine neue virtuelle Python-Umgebung eingerichtet.

Folgende Prüfungen wurden durchgeführt:

- Erstellung eines lokalen Git-Repositories.
- Erstellung eines neuen Git-Clones.
- Einrichtung einer neuen virtuellen Umgebung.
- Installation der definierten Python-Abhängigkeiten.
- Überprüfung der Abhängigkeiten mittels `pip check`.
- Erstellung einer separaten MySQL-Testdatenbank.
- Import des bereitgestellten Datenbankschemas.
- Überprüfung der sieben erwarteten Datenbanktabellen.
- Überprüfung der Datenbankkonfiguration.
- Ausführung der automatisierten Tests.

Während der Release-Verifikation wurden Probleme bezüglich des Konfigurationspfads sowie der nativen Implementierung von MySQL Connector/Python identifiziert.

Der Konfigurationspfad wurde eindeutig festgelegt. Die native C-Erweiterung wurde durch die Python-basierte Implementierung des Connectors umgangen.

Die abschließende Release-Verifikation dient der Überprüfung der grundsätzlichen Installierbarkeit und Ausführbarkeit der Anwendung.

Sie ersetzt keine umfassenden Integrations-, Last-, Sicherheits- oder Parallelitätstests. Diese werden im Rahmen zukünftiger Versionen weiter ausgebaut.

Der Referenzlauf auf macOS 27.2.1 mit Python 3.13.7 hat alle 62 Testmethoden aus `frontend/tests/test_frontend.py` ausgeführt. Jede Methode zählt einmal, auch wenn sie mehrere Pfade, Module oder Eingaben als Untertests prüft.

| Testklasse | Definiert | Bestanden | Fehlgeschlagen | Fehler im Testablauf | Übersprungen |
| --- | ---: | ---: | ---: | ---: | ---: |
| ServerTests | 12 | 12 | 0 | 0 | 0 |
| JavaScriptTests | 48 | 48 | 0 | 0 | 0 |
| SourceContractTests | 2 | 2 | 0 | 0 | 0 |
| **Frontend gesamt** | **62** | **62** | **0** | **0** | **0** |

Separat liefen die **35 bestehenden Pytest-Fälle** aus `tests/test_buchungslogik.py` mit pytest 9.2.0 durch. Alle 35 bestanden. Die Zahlen beziehen sich auf diese beiden ausdrücklich ausgewählten Dateien.

### Backend-Regressionstests und tägliche Pausen

Am 26.11.2026 wurden alle 15 Testfälle aus `tests/test_daily_breaks.py` erfolgreich ausgeführt.

Ergebnis: `15 passed`

Die Tests überprüfen die Verwaltung täglich wiederkehrender Pausen sowie ausgewählte Funktionen der Buchungslogik und der REST-API.

Folgende Bereiche werden getestet:

- Persistente Speicherung und Aktualisierung täglicher Pausen.
- Revisionsbasierte Konflikterkennung bei veralteten Änderungen.
- Validierung ungültiger und überlappender Pausenintervalle.
- Migration der früheren JSON-Konfiguration in den SQLite-Pausenspeicher.
- Fehlerbehandlung bei beschädigten Speicherdateien.
- Erkennung zeitlicher Überschneidungen zwischen Terminen und Pausen.
- Berücksichtigung von Pausen bei tagesübergreifenden Terminen.
- Filterung verfügbarer Startzeiten unter Berücksichtigung der vollständigen Termindauer.
- Durchsetzung der Pausenregeln bei direkten Buchungsanfragen an das Backend.
- Überprüfung von Commit- und Rollback-Aufrufen bei erfolgreichen beziehungsweise abgelehnten Buchungen.
- Synchronisation von Pausenänderungen während einer laufenden Regeltransaktion.
- Serialisierung bestehender Termine über die REST-API.
- Löschen vorhandener Termine und Fehlerbehandlung bei unbekannten Termin-IDs.

**Testisolierung**

Für die Tests wird eine temporäre SQLite-Datenbank verwendet. Mithilfe der Pytest-Fixtures `tmp_path` und `monkeypatch` werden die Pfade des Pausenspeichers und der früheren JSON-Konfiguration für jeden Test isoliert.

MySQL-Verbindungen und Datenbankzugriffe werden durch Mock-Objekte simuliert. Dadurch werden keine tatsächlichen Kunden-, Mitarbeiter- oder Buchungsdaten verändert.

Die Tests überprüfen sowohl einzelne Funktionen als auch das Zusammenspiel ausgewählter Backend-Komponenten. Sie stellen jedoch keine vollständigen Integrationstests mit einer realen MySQL-Datenbank dar.

**Testausführung**

Die Tests werden aus dem Hauptverzeichnis des Projekts mit aktivierter virtueller Python-Umgebung ausgeführt:

```bash
python -m pytest tests/test_daily_breaks.py -v
```

## Teststrategie und geprüfte Funktionen

| Bereich | Vorgehen und Prüfumfang |
| --- | --- |
| ServerTests | Ein echter lokaler HTTP-Client spricht mit dem Frontend-Proxy. Ein zweiter HTTP-Server simuliert FastAPI. Geprüft werden die Auslieferung öffentlicher Dateien und JavaScript-MIME-Typen, gesperrte Dateipfade, Host und Origin sowie die Weiterleitung von Methode, Pfad, Query und JSON für Leistungen, Gäste, Termine und tägliche Pausen. Die Tests prüfen auch HTTP 409 bei Konflikten und HTTP 502 bei unerreichbarem Backend. |
| JavaScriptTests | JavaScriptCore prüft die Syntax und führt Code aus `domain.js`, `api.js` und `app.js` aus. Für die Ausführung entfernt der Test die Moduldeklarationen und simuliert unter anderem DOM, Storage und Fetch. Geprüft werden der Buchungsablauf von der Auswahl bis zur Bestätigung, Validierung, verspätete Antworten, Konflikte und der Schutz vor erneutem Absenden bei unklarem Buchungsstatus. Weitere Fälle betreffen Terminverwaltung, Mitarbeitereinrichtung, Arbeitszeiten, Abwesenheiten, Pausen, Kalendergrenzen und Kalenderexport. |
| SourceContractTests | Zwei statische Prüfungen lesen `main.py` als Python-Syntaxbaum. Die erste gleicht die gefundenen FastAPI-Routenmuster anhand konkreter Beispielpfade mit der Freigabeliste des Proxys ab. Die zweite prüft die genaue Feldmenge von `TerminErstellen` auf `kunde_id`, `mitarbeiter_id`, `service_id` und `start_at`. |
| Zentrale Buchungslogik | Pytest prüft Überschneidungen einschließlich direkt angrenzender Termine, Arbeitszeitgrenzen, Terminenden, mögliche Startzeiten und die Umwandlung von MySQL-Zeitwerten. Beim Laden bestehender Termine prüfen simulierte Verbindungen und Cursor die SQL-Parameter und die Ressourcenfreigabe, auch im Fehlerfall. |

Ein vollständiger Ablauf im echten Browser mit FastAPI und MySQL sowie konkurrierende Buchungen in parallelen Datenbanktransaktionen liegen außerhalb dieser beiden Testläufe.



## Ausführung nach dem Klonen

Im Projektstamm lässt sich die Frontend-Datei direkt mit der Python-Standardbibliothek starten. So ist die Auswahl unabhängig von weiteren Dateien im Testverzeichnis.

```bash
python3 -B frontend/tests/test_frontend.py -v
```

Für die zentrale Buchungslogik in einer Python-Umgebung mit den Projektabhängigkeiten:

```bash
python -m pip install -r requirements.txt
python -B -m pytest -p no:cacheprovider -q tests/test_buchungslogik.py
```

Der Pytest-Lauf wurde mit einer vorhandenen virtuellen Umgebung verifiziert. Eine Neuinstallation der Abhängigkeiten war kein Teil dieser Prüfung.

### Beachten:

Die 48 JavaScript-Tests verwenden das macOS Systemframework JavaScriptCore. Auf Systemen ohne dieses Framework werden die entsprechenden Tests übersprungen. 