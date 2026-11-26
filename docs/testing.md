# Teststand für Envion Booking v1.0

## Ergebnis vom 26.11.2026

Der Referenzlauf auf macOS 27.2.1 mit Python 3.13.7 hat alle 62 Testmethoden aus `frontend/tests/test_frontend.py` ausgeführt. Jede Methode zählt einmal, auch wenn sie mehrere Pfade, Module oder Eingaben als Untertests prüft.

| Testklasse | Definiert | Bestanden | Fehlgeschlagen | Fehler im Testablauf | Übersprungen |
| --- | ---: | ---: | ---: | ---: | ---: |
| ServerTests | 12 | 12 | 0 | 0 | 0 |
| JavaScriptTests | 48 | 48 | 0 | 0 | 0 |
| SourceContractTests | 2 | 2 | 0 | 0 | 0 |
| **Frontend gesamt** | **62** | **62** | **0** | **0** | **0** |

Separat liefen die **35 bestehenden Pytest-Fälle** aus `tests/test_buchungslogik.py` mit pytest 9.2.0 durch. Alle 35 bestanden. Die Zahlen beziehen sich auf diese beiden ausdrücklich ausgewählten Dateien.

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

### Pfade und Plattformen

- **Arbeitsverzeichnis.** Testmodul und Frontend-Server bestimmen ihre Projektpfade relativ zu `__file__`. Ein zweiter Lauf aus einem fremden Arbeitsverzeichnis, mit einer verschobenen Kopie der benötigten Quelldateien und einem Leerzeichen im Projektpfad, ergab auf demselben Mac erneut 62 bestandene Tests. Im bereitgestellten Verzeichnis fehlen Git-Metadaten. Geprüft wurde daher die Quellkopie. Welche Dateien ein veröffentlichter Git-Checkout tatsächlich enthält, bleibt offen.
- **JavaScriptCore.** Die 48 JavaScriptTests laden per `ctypes` das macOS-Systemframework unter `/System/Library/Frameworks/JavaScriptCore.framework/JavaScriptCore`. Schlägt das Laden mit `OSError` fehl, meldet jede Methode einen Skip. Das ist auf üblichen Linux- und Windows-Installationen zu erwarten. Node.js wird vom Testcode nicht verwendet. Die Aussagen zu Linux und Windows leiten sich aus dem Quellcode ab.
- **Lokale Ports.** Die ServerTests benötigen freie, vom Betriebssystem zugewiesene TCP-Ports auf `127.0.0.1`. Im ersten, eingeschränkten Lauf bestanden 50 Methoden. Ein `PermissionError` beim Öffnen des ersten Ports in `ServerTests.setUpClass` verhinderte den Start der zwölf Servermethoden. Der Runner meldete einen Klassenaufbaufehler. Mit erlaubtem Loopback-Zugriff bestand anschließend die vollständige Suite.
