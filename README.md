# Envion Booking

Webbasierte Terminbuchung und Verwaltung von Dienstleistungen, Mitarbeitenden und Verfügbarkeiten.

Version: 1.0 · Portfolio-Release 
Entwicklung: Dorant Gjikokaj

## Projektübersicht

Envion Booking ist eine Full-Stack-Anwendung, die wiederkehrende Prozesse rund um die Terminvereinbarung automatisiert. Das Projekt verbindet eine browserbasierte Buchungsoberfläche mit einer REST-API, einer zentralen Buchungslogik und einer relationalen MySQL-Datenbank.

Der Schwerpunkt liegt auf der serverseitigen Validierung von Buchungen, der Berechnung verfügbarer Termine und der strukturierten Verwaltung der hierfür benötigten Daten.

> **Entwicklungsstand:** Version 1.0 ist ein Portfolio- und Demonstrationsprojekt. Die Anwendung ist nicht für einen ungeschützten öffentlichen Produktivbetrieb oder die Verarbeitung realer Kundendaten vorgesehen.

## Funktionsumfang

- Terminbuchung mit Auswahl von Dienstleistung, Mitarbeiter, Datum und Startzeit
- Kundenanlage und Zuordnung von Buchungen zu bestehenden Kunden
- Verwaltung von Dienstleistungen, Preisen und Leistungsdauer
- Verwaltung von Mitarbeitenden und Mitarbeiter-Service-Zuordnungen
- Verwaltung von Arbeitszeiten, Abwesenheiten und täglichen Pausen
- Berechnung verfügbarer Startzeiten in einem standardmäßigen 15-Minuten-Raster
- Serverseitige Prüfung auf zeitliche Konflikte und ungültige Buchungsbedingungen
- Terminübersicht und transaktionsgestützte Speicherung von Buchungen
- Speicherung des Dienstleistungspreises zum Buchungszeitpunkt (`preis_snapshot`)

## Technologie-Stack

| Bereich | Technologien |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Frontend | HTML, CSS, Vanilla JavaScript |
| Datenbank | MySQL, MySQL Connector/Python |
| Lokale Pausenkonfiguration | SQLite |
| Tests | Pytest, unittest |

## Systemarchitektur

```mermaid
flowchart LR
    A[Browser / Frontend] -->|HTTP| B[Lokaler Frontend-Proxy]
    B -->|REST / JSON| C[FastAPI]
    C --> D[Buchungslogik]
    C --> E[(MySQL)]
    D --> E
    D --> F[(Lokale Pausenregeln)]
```

Die Anwendung basiert auf einer dreischichtigen Architektur. Das Frontend übernimmt Darstellung und Interaktion, das Backend die Geschäftslogik und Validierung, MySQL die persistente Speicherung der zentralen Anwendungsdaten. Der lokale Proxy leitet API-Anfragen weiter; die Pausenregeln werden im Backend verarbeitet.

### Ablauf einer Buchung

1. Existenz des Kunden und der Dienstleistung überprüfen.
2. Aktivität des Mitarbeiters und Servicezuordnung validieren.
3. Terminendzeit anhand der Dienstleistungsdauer berechnen.
4. Tägliche Pausen, Arbeitszeiten und Abwesenheiten berücksichtigen.
5. Überschneidungen mit bestehenden aktiven Buchungen prüfen.
6. Termin einschließlich Preis-Snapshot innerhalb einer Datenbanktransaktion speichern.
7. Buchungsbestätigung zurückgeben oder bei einem Fehler die Transaktion zurücksetzen.

Die Konfliktprüfung verwendet halb offene Zeitintervalle: Ein Termin darf unmittelbar nach einem anderen beginnen. Die vollständige Absicherung gegen konkurrierende Buchungen ist nicht nachgewiesen.

## Projektstruktur

```text
backend/          REST-API, Buchungslogik, Datenbankzugriff
frontend/         Benutzeroberfläche und lokaler Proxy
  tests/          Frontend- und Proxytests
datenbank/        SQL-Datenbankschema
docs/             Technische Dokumentation
tests/            Automatisierte Backend-Tests
requirements.txt Python-Abhängigkeiten
.gitignore        Ausschluss lokaler und sensibler Dateien
README.md         Projektübersicht und Startanleitung
```

## Installation und lokale Ausführung

### 1. Voraussetzungen

- Python 3 (bisher dokumentierte Entwicklungsumgebung: Python 3.13.7 unter macOS)
- Laufender MySQL-Server und ein Datenbankbenutzer mit den erforderlichen Berechtigungen
- Zugriff auf das vollständige SQL-Datenbankschema

Das Frontend benötigt weder npm noch einen separaten Build-Prozess.

### 2. Python-Umgebung einrichten

Das Repository klonen oder herunterladen und ein Terminal im Projektstammverzeichnis öffnen.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Unter Windows (PowerShell) erfolgt die Aktivierung mit `.\.venv\Scripts\Activate.ps1`.

### 3. Datenbank einrichten

Eine neue, leere lokale MySQL-Datenbank erstellen, beispielsweise `envion_booking`, und das vollständige SQL-Schema aus `datenbank/` importieren. Der tatsächliche Dateiname und gegebenenfalls im Schema enthaltene Datenbankanweisungen sind dabei zu berücksichtigen.

Beispiel, sofern die Schemadatei `schema.sql` heißt und keine abweichende Datenbank auswählt:

```bash
mysql -u root -p -e 'CREATE DATABASE envion_booking CHARACTER SET utf8mb4;'
mysql -u root -p envion_booking < datenbank/schema.sql
```

Für die Anwendung sollte ein eigener Datenbankbenutzer mit den notwendigen Berechtigungen eingerichtet werden. Ausschließlich synthetische Beispieldaten verwenden. Für eine Buchung müssen insbesondere Dienstleistungen, aktive Mitarbeitende, passende Servicezuordnungen und Arbeitszeiten vorhanden sein.

### 4. Umgebungsvariablen konfigurieren

Die lokale Datei `backend/.env` aus der bereitgestellten `.env.example`-Vorlage erstellen und mit den eigenen Datenbankzugangsdaten befüllen:

```dotenv
DB_HOST=127.0.0.1
DB_USER=envion_user
DB_PASSWORD=YOUR_LOCAL_PASSWORD
DB_NAME=envion_booking
```

Die Werte sind Beispiele. Die tatsächlichen Zugangsdaten dürfen nicht ins Repository übernommen werden.

### 5. Backend starten

Im Projektstammverzeichnis bei aktivierter virtueller Umgebung:

```bash
python -m uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

### 6. Frontend starten

In einem zweiten Terminal im Projektstammverzeichnis die virtuelle Umgebung aktivieren und folgenden Befehl ausführen:

```bash
python frontend/serve.py --port 3000
```

| Oberfläche | Lokale Adresse |
| --- | --- |
| Startseite | http://127.0.0.1:3000/ |
| Terminbuchung | http://127.0.0.1:3000/#book |
| Verwaltung | http://127.0.0.1:3000/#admin |
| Swagger UI | http://127.0.0.1:8000/docs |

Beide Server müssen während der Nutzung laufen. Die lokalen Entwicklungsserver sind nicht für den öffentlichen Produktivbetrieb vorgesehen.

## REST-API

Zentrale Endpunkte sind:

- `GET /verfuegbare-termine` – verfügbare Startzeiten für Mitarbeiter, Dienstleistung und Datum ermitteln.
- `POST /termine` – eine Terminbuchung validieren und speichern.
- `GET /termine` – bestehende Termine abrufen.

Die API stellt weitere Endpunkte zur Verwaltung der Anwendungsdaten bereit. Die vollständigen Request- und Response-Schemata können in der automatisch erzeugten Swagger-Dokumentation eingesehen werden.

## Tests und Qualitätssicherung

Die automatisierten Tests der zentralen Buchungslogik umfassen nach aktuellem Entwicklungsstand 35 Testfälle. Dazu gehören Prüfungen der Terminüberschneidungen, Arbeitszeitgrenzen, Terminendzeiten, Startzeitgenerierung, MySQL-Zeitkonvertierung und des Ladens bestehender Termine mit simulierten Datenbankzugriffen.

```bash
python -m pytest tests/test_buchungslogik.py -v
```

Alle Pytest-Tests im Verzeichnis `tests/` ausführen:

```bash
python -m pytest -v tests/
```

Frontend- und Proxytests separat ausführen:

```bash
python3 -B frontend/tests/test_frontend.py -v
```

Ein Teil der JavaScript-Tests verwendet macOS-spezifische Komponenten. Auf anderen Betriebssystemen können diese Tests übersprungen werden. Die Anzahl der Tests der Buchungslogik ist nicht mit der Gesamtzahl aller automatisierten Tests gleichzusetzen.

## Bekannte Einschränkungen

- Keine Authentifizierung oder rollenbasierte Autorisierung; die Verwaltungsoberfläche und API sind nicht für öffentliche Zugriffe abgesichert.
- Kein vollständiger automatisierter Nachweis der Datenbankintegration, des Rollback-Verhaltens und der Konfliktsicherheit bei parallelen Buchungen. Die lokale Serialisierung über Pausenregeln ersetzt keine serverübergreifende Sperrstrategie.
- Keine vollständige Stornierungs- oder Terminänderungsfunktion und kein separates Mitarbeiter-Dashboard.
- Keine abgeschlossene Datenschutz-, Sicherheits- oder Produktionsprüfung.
- Terminzeiten werden als lokale Zeiten ohne Zeitzonenoffset verarbeitet (Europe/Berlin); Buchungen über Mitternacht werden abgelehnt.

## Dokumentation

Die weiterführende technische Dokumentation befindet sich in `docs/`:

- [Entwicklerdokumentation](docs/entwicklung.md)
- [API-Dokumentation](docs/api.md)
- [Datenbankdokumentation](docs/database.md)
- [Testdokumentation](docs/testing.md)

## Ausblick

Zukünftige Versionen können die Zugriffskontrolle, das Mitarbeiter-Dashboard, Terminänderungen und Stornierungen sowie die Transaktions- und Konfliktsicherheit erweitern. Weitere Integrations- und End-to-End-Tests sowie eine abgesicherte Deployment-Konfiguration sind ebenfalls vorgesehen.

---

Envion Booking · Version 1.0
