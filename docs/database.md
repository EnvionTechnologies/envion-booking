# Datenbankdesign – Envion Booking

Stand: 26. November 2026

Envion Booking speichert Kundenkontakte, Leistungen, Mitarbeitende und Buchungen
in der MySQL-Datenbank `terminlogik`. Die sieben Tabellen verwenden InnoDB und
sind durch Primär- und Fremdschlüssel miteinander verbunden.

Diese Beschreibung wurde mit `SHOW CREATE TABLE` der lokalen Entwicklungsdatenbank,
[dem vorhandenen SQL-Skript](../datenbank/schema.sql) und dem Backend abgeglichen.
Für den Abgleich wurden ausschließlich Tabellenstrukturen gelesen, keine Kundendaten.
Die geprüften Tabellen verwenden `utf8mb4` und die Kollation `utf8mb4_0900_ai_ci`.

Die täglichen gemeinsamen Pausen liegen derzeit separat in einer SQLite-Datei im
Backend. Eine Übernahme dieser Regeln nach MySQL ist noch nicht implementiert.

## 1. Beziehungen


Ein Termin gehört genau einem Kundenkontakt, einer Leistung und einem Mitarbeiter.
Jeder dieser Stammdatensätze kann mit mehreren Terminen verbunden sein.
Die n:m-Beziehung zwischen Mitarbeitenden und Leistungen wird durch
`mitarbeiter_services` aufgelöst.

## 2. Tabellen und Spalten

In den folgenden Tabellen bedeutet „Pflicht“, dass die Spalte `NOT NULL` ist.
Alle `id`-Spalten sind Primärschlüssel vom Typ `INT` mit `AUTO_INCREMENT`.
Die Zuordnungstabelle besitzt stattdessen einen zusammengesetzten Primärschlüssel.

### kunden

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Kontakt-ID |
| `name` | VARCHAR(100) | Ja | Name des Kundenkontakts |
| `email` | VARCHAR(150) | Ja | Angegebene E-Mail-Adresse |

`email` besitzt keinen UNIQUE-Constraint. Der aktuelle Buchungsprozess legt einen
neuen Gastkontakt an; dieselbe E-Mail-Adresse darf mehrfach vorkommen. Der Datensatz
ist kein verifiziertes Benutzerkonto. E-Mail-Format und Namenslänge werden zusätzlich
über die API-Modelle geprüft.

### services

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Leistungs-ID |
| `name` | VARCHAR(100) | Ja | Bezeichnung |
| `preis` | DECIMAL(10,2) | Ja | Aktueller Angebotspreis |
| `dauer_minuten` | INT | Ja | Dauer der Leistung in Minuten |

Die Dauer bestimmt die Endzeit einer Buchung und welche Startzeiten angeboten
werden können. Die Tabelle besitzt derzeit keine CHECK-Constraints für positive
Preise oder Dauern. Die API validiert `preis > 0` und eine Dauer von 1 bis 1440 Minuten.
Diese API-Prüfungen gelten nicht automatisch für direkte SQL-Schreibzugriffe.

### mitarbeiter

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Mitarbeiter-ID |
| `name` | VARCHAR(100) | Ja | Anzeigename |
| `email` | VARCHAR(150) | Nein | Optionale E-Mail-Adresse |
| `aktiv` | BOOLEAN / TINYINT(1) | Ja | Aktivstatus, Standardwert TRUE |

Der UNIQUE-Index `uq_mitarbeiter_email` verhindert doppelte nicht-NULL-E-Mail-Adressen.
Die API deaktiviert Mitarbeitende über `aktiv = FALSE`, statt sie zu löschen.
Damit bleiben bestehende Termine und Zuordnungen erhalten. Neue Buchungen setzen
im Backend einen aktiven Mitarbeiter voraus.

### mitarbeiter_services

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `mitarbeiter_id` | INT | Ja | Fremdschlüssel auf `mitarbeiter.id` |
| `service_id` | INT | Ja | Fremdschlüssel auf `services.id` |

Der gemeinsame Primärschlüssel `(mitarbeiter_id, service_id)` verhindert doppelte
Zuordnungen. Beide Fremdschlüssel verwenden `ON DELETE RESTRICT`.
Die Buchungslogik prüft, ob die gewünschte Kombination existiert.

### arbeitszeiten

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Arbeitszeit-ID |
| `mitarbeiter_id` | INT | Ja | Fremdschlüssel auf `mitarbeiter.id` |
| `wochentag` | TINYINT | Ja | 1 = Montag bis 7 = Sonntag |
| `startzeit` | TIME | Ja | Beginn des Arbeitszeitfensters |
| `endzeit` | TIME | Ja | Ende des Arbeitszeitfensters |

Mehrere Zeitfenster pro Mitarbeiter und Wochentag sind möglich.
`chk_wochentag` begrenzt den Wochentag auf 1 bis 7;
`chk_arbeitszeiten` verlangt `startzeit < endzeit`.
Überlappende Zeitfenster werden beim Anlegen durch das Backend geprüft,
nicht durch einen tabellenübergreifenden Datenbank-Constraint.

### abwesenheiten

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Abwesenheits-ID |
| `mitarbeiter_id` | INT | Ja | Fremdschlüssel auf `mitarbeiter.id` |
| `start_at` | DATETIME | Ja | Beginn der Abwesenheit |
| `ende_at` | DATETIME | Ja | Ende der Abwesenheit |
| `grund` | VARCHAR(255) | Nein | Optionale Beschreibung |

Abwesenheiten sind konkrete Datumsintervalle, beispielsweise Urlaub oder eine
individuelle Pause. Sie können mehrere Tage umfassen. `chk_abwesenheit` verlangt
`start_at < ende_at`. Täglich wiederkehrende gemeinsame Pausen werden hiervon
getrennt gespeichert (siehe Abschnitt 6).

### termine

| Spalte | Datentyp | Pflicht | Bedeutung |
|---|---|---|---|
| `id` | INT | Ja | Eindeutige Buchungsnummer |
| `kunde_id` | INT | Ja | Fremdschlüssel auf `kunden.id` |
| `service_id` | INT | Ja | Fremdschlüssel auf `services.id` |
| `mitarbeiter_id` | INT | Ja | Fremdschlüssel auf `mitarbeiter.id` |
| `start_at` | DATETIME | Ja | Terminbeginn |
| `ende_at` | DATETIME | Ja | Terminende |
| `preis_snapshot` | DECIMAL(10,2) | Ja | Preis zum Buchungszeitpunkt |
| `status` | ENUM | Ja | Standardwert `gebucht` |
| `notiz` | TEXT | Nein | Optionale Notiz; derzeit nicht über die Buchungs-API erfasst |
| `erstellt_am` | TIMESTAMP | Ja | Erstellungszeitpunkt, Standard `CURRENT_TIMESTAMP` |

Zulässige Statuswerte sind `gebucht`, `bestaetigt`, `abgeschlossen` und `storniert`.
Neue Buchungen erhalten `gebucht`. Eine API zur Änderung des Status ist derzeit
nicht implementiert. Bei der Belegungsprüfung blockieren `gebucht` und `bestaetigt`
das Zeitfenster; die Verwaltungsübersicht zeigt alle Statuswerte.

`chk_termin_zeit` verlangt `start_at < ende_at`, `chk_termin_preis` einen
nichtnegativen gespeicherten Preis. `preis_snapshot` erhält den vereinbarten Preis
auch bei späteren Preisänderungen. Namen werden hingegen aus den aktuellen
Stammdaten gelesen und nicht als historischer Stand kopiert.

`start_at` und `ende_at` enthalten nach dem aktuellen Anwendungsvertrag lokale
Europe/Berlin-Zeitangaben ohne Offset. Die DATETIME-Spalten speichern keine
Zeitzoneninformation. Eine UTC-basierte Speicherung und die eindeutige Behandlung
doppelt auftretender Uhrzeiten bei der Zeitumstellung sind noch kein Bestandteil
dieses Datenmodells.

## 3. Fremdschlüssel und Löschen

Alle im Schema definierten Fremdschlüssel verwenden `ON DELETE RESTRICT`.
Ein referenzierter Stammdatensatz kann deshalb nicht gelöscht werden, solange
abhängige Datensätze auf ihn verweisen. Es gibt keine automatische Löschkaskade.

`DELETE /termine/{termin_id}` entfernt dagegen den ausgewählten Termin dauerhaft.
Kunde, Mitarbeiter und Leistung bleiben erhalten. Dies ist keine Stornierung:
Der Termin bleibt nicht mit Status `storniert` in der Historie stehen.
Eine unbekannte Termin-ID führt zu HTTP 404, erfolgreiches Löschen zu HTTP 204.

## 4. Indizes

Neben Primärschlüsseln und dem eindeutigen Mitarbeiter-E-Mail-Index bestehen:

| Index | Spalten | Bezug zu Abfragen |
|---|---|---|
| `idx_arbeitszeiten` | `mitarbeiter_id, wochentag` | Arbeitszeitfenster einer Person an einem Wochentag |
| `idx_abwesenheiten` | `mitarbeiter_id, start_at, ende_at` | Abwesenheiten im relevanten Zeitraum |
| `idx_termine_mitarbeiter_zeit` | `mitarbeiter_id, start_at, ende_at` | Belegungsprüfung für eine Person |
| `idx_termine_kunde` | `kunde_id` | Zuordnung zum Kundenkontakt |
| `idx_termine_status` | `status` | Auswahl nach Status |

Zusätzlich sind `service_id` in `termine` und `mitarbeiter_services` zur Unterstützung
der Fremdschlüssel indiziert. Die Indizes sind keine Sperre gegen überlappende
Buchungen. Ihre tatsächliche Nutzung und Leistung bei größeren Datenmengen wurden
hier nicht durch Ausführungspläne oder Lasttests bewertet.

## 5. Geschäftsregeln und Transaktionen

[Die Buchungslogik](../backend/booking_logic.py) prüft Kunden, Leistung,
Mitarbeiteraktivität und Leistungszuordnung, berechnet die Endzeit und kontrolliert
Arbeitszeiten, Abwesenheiten, tägliche Pausen und bestehende Belegungen.

Eine Buchung verwendet eine MySQL-Transaktion mit `READ COMMITTED`.
Erst nach den Prüfungen wird der Termin eingefügt und mit `commit()` gespeichert.
Bei Fehlern erfolgt ein `rollback()`. Der Kundendatensatz wird mit
`SELECT ... FOR UPDATE` gesperrt.

Diese Kundensperre allein verhindert keine konkurrierenden Buchungen verschiedener
Kunden bei demselben Mitarbeiter. Der aktuelle Pausenspeicher serialisiert zusätzlich
die über die Buchungsfunktion laufenden Buchungen bei gemeinsamer SQLite-Datei.
Dies ersetzt keine MySQL-basierte Sperrstrategie für mehrere Server mit getrennten
Pausenspeichern oder direkte SQL-Zugriffe. Parallelitätstests mit einer isolierten
MySQL-Datenbank bleiben ein offener Entwicklungsschritt.

## 6. Separater Speicher für tägliche Pausen

[backend/daily_breaks.py](../backend/daily_breaks.py) verwaltet wiederkehrende
Pausen in `backend/daily-breaks.sqlite3`. Der Pfad lässt sich mit
`ENVION_BREAKS_DB` konfigurieren. SQLite gehört zur Python-Standardbibliothek.

Die Tabelle `rules` enthält genau den Konfigurationsdatensatz mit `id = 1` und
einem JSON-Text in `payload`. Beispiel mit fiktiven Uhrzeiten:

```json
{"breaks":[{"start":"12:00","end":"12:30"}],"revision":1}
```

Die Regeln gelten täglich für alle Mitarbeitenden. Die Revision schützt vor
veralteten Änderungen aus parallel geöffneten Dialogen. Eine SQLite-Transaktion
hält den Regelstand bis zum Abschluss der MySQL-Buchung fest.

Die frühere JSON-Konfiguration wird, sofern vorhanden, aus
`backend/.daily-breaks.json` einmalig übernommen. Danach ist SQLite maßgeblich;
die JSON-Datei ist keine laufend aktualisierte Sicherung.

Bei Sicherungen oder Umzügen müssen derzeit MySQL und der SQLite-Pausenspeicher
berücksichtigt werden. Lokale Datenbankdateien und Zugangsdaten gehören nicht ins
Repository. Eine eigene MySQL-Tabelle für Pausen ist eine mögliche spätere
Vereinheitlichung, aber noch nicht umgesetzt.


## 7. Datenbankverbindung und Konfiguration

Die Datenbankverbindung wird zentral über das Modul `backend/database.py` verwaltet.

Die Zugangsdaten werden nicht unmittelbar im Quellcode hinterlegt, sondern über Umgebungsvariablen bereitgestellt.

Die Konfigurationsdatei `.env` befindet sich im Hauptverzeichnis des Projekts. Der absolute Pfad wird ausgehend vom Speicherort des Datenbankmoduls ermittelt:

```python
PROJEKT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJEKT_ROOT / ".env")
```

Dadurch erfolgt das Laden der Konfiguration unabhängig vom aktuellen Arbeitsverzeichnis des Prozesses.

Für den Verbindungsaufbau wird die Python-basierte Implementierung von MySQL Connector/Python (`use_pure=True`) verwendet.

Die maximale Wartezeit für den Verbindungsaufbau ist auf zehn Sekunden begrenzt.

Die veröffentlichte Datei `datenbank/schema.sql` enthält ausschließlich die Datenbankstruktur. Personenbezogene Daten, Entwicklungsdaten und Buchungsdaten werden nicht mitgeliefert.

Die Datenbank muss nach der Installation individuell eingerichtet und mit den benötigten Stammdaten befüllt werden.


## 8. Weiterführende Dokumentation

- [REST-API](api.md): Endpunkte, Anfrageformate und Antworten.
- [Architektur](architecture.md): Aufgaben von Frontend, Proxy und Backend.
- [Tests](testing.md): Testausführung und bekannte Testlücken.