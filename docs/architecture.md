# Systemarchitektur – Envion Booking

## 1. Übersicht

Envion Booking ist eine webbasierte Anwendung zur Verwaltung und Buchung von Terminen.

Das System verwendet eine mehrschichtige Architektur. Die Benutzeroberfläche ist von der Geschäftslogik und der Datenhaltung getrennt.

Die wesentlichen Komponenten sind:

- Frontend
- Lokaler Proxy
- FastAPI-Backend
- Relationale MySQL-Datenbank

Die Trennung ermöglicht es, die einzelnen Komponenten unabhängig voneinander weiterzuentwickeln und zu testen.

## 2. Architektur und Kommunikation

Die Kommunikation zwischen den Komponenten erfolgt nach folgendem Prinzip:

Frontend → Proxy → FastAPI → MySQL

### 2.1 Frontend

Das Frontend stellt die Benutzeroberfläche für Kunden und die Verwaltung bereit.

Zu den wesentlichen Funktionen gehören:

- Auswahl einer Dienstleistung
- Auswahl eines Mitarbeiters
- Auswahl des gewünschten Datums
- Darstellung verfügbarer Startzeiten
- Erstellung einer Terminbuchung
- Anzeige gespeicherter Termine einschließlich vergangener und stornierter Einträge
- Verwaltung von Dienstleistungen und Mitarbeitenden
- Verwaltung von Arbeitszeiten und Abwesenheiten

Das Frontend sendet HTTP-Anfragen an die API und verarbeitet die empfangenen Antworten.

Die endgültige Prüfung, ob ein Termin gebucht werden darf, erfolgt im Backend.

### 2.2 Lokaler Proxy

Der Proxy bildet die Vermittlungsschicht zwischen Frontend und FastAPI-Backend.

Er leitet API-Anfragen an das Backend weiter und ermöglicht eine zentrale Konfiguration der Backend-Adresse.

Die genaue Proxy-Konfiguration hängt von der verwendeten lokalen Entwicklungsumgebung ab.

Der Proxy ist nicht für die verbindliche Prüfung der Buchungsregeln zuständig.

### 2.3 FastAPI-Backend

Das Backend wurde mit Python und FastAPI entwickelt.

Es verarbeitet API-Anfragen, führt Datenbankoperationen aus und setzt die Geschäftsregeln der Anwendung durch.

Zu den wichtigsten Aufgaben gehören:

- Validierung von Kunden und Dienstleistungen
- Prüfung der Mitarbeiter-Service-Zuordnung
- Berechnung der Termindauer und Endzeit
- Prüfung von Arbeitszeiten
- Berücksichtigung von Abwesenheiten
- Erkennung von Terminüberschneidungen
- Erstellung und Speicherung von Buchungen
- Rückgabe verfügbarer Startzeiten

Die Buchungslogik befindet sich insbesondere im Modul 
'booking_logic.py'.

Die API-Endpunkte werden über FastAPI bereitgestellt.

### 2.4 MySQL-Datenbank

Die relationale MySQL-Datenbank speichert die persistenten Geschäftsdaten.

Dazu gehören unter anderem:

- Kunden
- Dienstleistungen
- Mitarbeitende
- Mitarbeiter-Service-Zuordnungen
- Arbeitszeiten
- Abwesenheiten
- Termine

Die Verknüpfung der Tabellen erfolgt über Primär- und Fremdschlüssel.

Weitere Informationen befinden sich in `docs/database.md`.

## 3. Ablauf einer Terminbuchung

Eine Terminbuchung durchläuft mehrere Verarbeitungsschritte.

1. Der Kunde wählt eine Dienstleistung aus.
2. Das System zeigt die dafür vorgesehenen Mitarbeitenden an.
3. Der Kunde wählt einen Mitarbeiter und ein Datum.
4. Das Frontend fordert die verfügbaren Startzeiten beim Backend an.
5. Das Backend berechnet die möglichen Startzeiten anhand der Arbeitszeiten, Termindauer, Abwesenheiten und bereits bestehenden Buchungen.
6. Der Kunde wählt einen verfügbaren Termin.
7. Das Frontend sendet die Buchungsanfrage an das Backend.
8. Das Backend überprüft die Buchungsbedingungen erneut.
9. Bei erfolgreicher Prüfung wird der Termin in der Datenbank gespeichert.
10. Das Backend gibt eine Antwort an das Frontend zurück.

Die erneute Prüfung bei der Buchung ist notwendig, da sich die Verfügbarkeit zwischen der Anzeige der Startzeiten und dem Absenden der Buchung ändern kann.

## 4. Geschäftslogik und Verantwortlichkeiten

### 4.1 Frontend

Das Frontend ist hauptsächlich für die Darstellung der Daten und die Benutzerinteraktion verantwortlich.

Es kann Eingaben vorab prüfen, um Bedienungsfehler frühzeitig zu erkennen.

Diese Prüfungen ersetzen jedoch keine serverseitige Validierung.

### 4.2 Backend

Das Backend ist für die verbindliche Durchsetzung der Buchungsregeln verantwortlich.

Eine Buchung darf nur erfolgen, wenn die notwendigen Bedingungen erfüllt sind.

Dazu gehören insbesondere:

- Existenz eines gültigen Kunden
- Existenz einer gültigen Dienstleistung
- Aktiver und zuständiger Mitarbeiter
- Termin innerhalb der Arbeitszeiten
- Keine Überschneidung mit einer relevanten Abwesenheit
- Keine Überschneidung mit einem bestehenden Termin

### 4.3 Datenbank

Die Datenbank gewährleistet die persistente Speicherung und unterstützt die Datenintegrität durch definierte Schlüssel und Constraints.

Die Geschäftslogik bleibt Aufgabe des Backends.

## 5. Arbeitszeiten, Abwesenheiten und tägliche Pausen

### 5.1 Arbeitszeiten

Die Arbeitszeiten definieren, innerhalb welcher Zeiträume ein Mitarbeiter grundsätzlich buchbar ist.

Bei der Berechnung verfügbarer Startzeiten berücksichtigt das Backend die festgelegten Arbeitszeiten und die Dauer der ausgewählten Dienstleistung.

### 5.2 Abwesenheiten

Abwesenheiten beschreiben Zeiträume, in denen ein Mitarbeiter nicht verfügbar ist.

Dies können beispielsweise Urlaubszeiten, individuelle Pausen oder sonstige Abwesenheiten sein.

Abwesenheiten werden über das Backend verarbeitet und in der Datenbank gespeichert.

Ein Termin darf nicht mit einer relevanten Abwesenheit kollidieren.

### 5.3 Tägliche Pausen im Backend

`backend/daily_breaks.py` validiert und speichert tägliche Pausen. FastAPI stellt
`GET /daily-breaks` und `PUT /daily-breaks` bereit. Das Frontend erfasst Uhrzeiten
und stellt Antworten dar; der Proxy leitet Anfragen unverändert weiter.

Die Regeln liegen in `backend/daily-breaks.sqlite3`, nicht in der MySQL-Datenbank.
Der Pfad kann über `ENVION_BREAKS_DB` konfiguriert werden. SQLite gehört zur
Python-Standardbibliothek. Die Datei bleibt über Neustarts erhalten und muss bei
Umzügen mitgenommen werden. Alle lokalen Backend-Prozesse müssen dieselbe Datei verwenden.

Die vorhandene JSON-Konfiguration wurde nach `backend/.daily-breaks.json`
verschoben und beim ersten Zugriff inklusive Revision importiert. Sie bleibt als
Migrationssicherung erhalten; danach ist SQLite maßgeblich. Eine beschädigte
Konfiguration führt zu HTTP 503, statt Pausen stillschweigend zu ignorieren.

`berechne_verfuegbare_startzeiten` filtert anhand der gesamten Leistungsdauer;
`buche_termin` prüft erneut vor dem INSERT. Direkte Backend-Aufrufe unterliegen
denselben Regeln. Termine dürfen genau zum Pausenbeginn enden oder am Pausenende
beginnen. Die Uhrzeiten entsprechen lokalen Zeiten in Europe/Berlin ohne Offset.

Eine SQLite-Schreibtransaktion hält die verwendeten Regeln bis zum Abschluss der
Buchung fest. Regeländerungen und Buchungen werden damit bei gemeinsamer lokaler
Datei serialisiert. Eine Revision verhindert veraltete Änderungen aus anderen
Dialogen. Dies ist keine verteilte Sperre für mehrere Server mit getrennten Dateien.
Bestehende Termine werden durch neue Pausen nicht nachträglich verändert.

## 6. Transaktionen und Datenkonsistenz

Die Erstellung eines Termins umfasst mehrere voneinander abhängige Prüfungen und Datenbankoperationen.

Daher verwendet die Buchungslogik Datenbanktransaktionen.

Eine erfolgreiche Buchung wird erst nach Abschluss der vorgesehenen Prüfungen bestätigt.

Bei einem Fehler muss verhindert werden, dass eine unvollständige Buchung dauerhaft gespeichert wird.

Die verwendete Transaktionsisolation und die Absicherung gegen parallele Buchungsanfragen sind gesondert zu überprüfen.

## 7. Sicherheit und Weiterentwicklung

Der aktuelle Entwicklungsstand dient zunächst als technisches Projektportfolio.

Für einen kommerziellen Betrieb sind weitere Sicherheitsmaßnahmen erforderlich.

Dazu zählen insbesondere:

- Authentifizierung
- Rollenbasierte Autorisierung
- Zugriffsschutz für Verwaltungsfunktionen
- Absicherung öffentlich erreichbarer API-Endpunkte
- Schutz personenbezogener Daten
- Sichere Konfiguration der Datenbankverbindung
- Protokollierung und angemessene Fehlerbehandlung

Diese Maßnahmen sind teilweise Gegenstand der zukünftigen kommerziellen Entwicklung.