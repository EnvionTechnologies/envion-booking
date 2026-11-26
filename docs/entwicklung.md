# Envion Booking – Entwicklerdokumentation

Projekt: Envion Booking  
Entwickelt mit: Python, FastAPI, MySQL, HTML, CSS, JavaScript  
Dokumentationsstand: 26.11.2026

---

## 1. Projektübersicht

### 1.1 Ziel des Projekts
Envion Booking ist eine webbasierte Terminbuchungsanwendung. Nutzer von Envion Booking können Ihre Kunden über 
Envion Booking Termine für angebotene Leistungen vereinbaren. Das Ziel ist, Arbeitsaufwand zu minimieren und 
wiederkehrende Prozesse zu automatisieren.


### 1.2 Funktionsumfang
- Verwaltung von Dienstleistungen
- Verwaltung von Mitarbeitenden und Servicezuordnungen
- Verwaltung von Arbeitszeiten und Abwesenheiten
- Berechnung verfügbarer Buchungszeiten
- Prüfung von Terminüberschneidungen
- Erstellung und Speicherung von Buchungen
- Kundenanlage im Buchungsprozess

### 1.3 Aktueller Entwicklungsstand
Das Projekt befindet sich in der Entwicklungs- und Testphase. Es ist noch nicht für einen ungeschützten öffentlichen Produktivbetrieb vorgesehen.



## 2. Entwicklung

### 2.1 Backend
- Python – Programmiersprache
- FastAPI – Bereitstellung der REST-API
- Pydantic – Validierung von Eingabedaten
- MySQL Connector – Kommunikation mit der Datenbank

### 2.2 Frontend
- HTML – Struktur der Benutzeroberfläche
- CSS – Gestaltung und responsives Layout
- Vanilla JavaScript – Interaktionen und Kommunikation mit der API

### 2.3 Datenbank
- MySQL – Persistente Speicherung von Kunden, Mitarbeitenden, Dienstleistungen und Buchungen

### 2.4 Entwicklungs- und Testwerkzeuge
- Uvicorn – Lokaler ASGI-Server
- Pytest – Tests der Python-Buchungslogik
- unittest – Frontend-, Proxy- und API-Vertragstests



## 3. Projektstruktur

### 3.1 Verzeichnisstruktur

backend: Dateien für die Buchungslogik sowie Verarbeitung von Anfragen und bereitstellen von Informationen
datenbank: Datenbank der Anwendung
frontend: Benutzeroberfläche und Test
docs: Dokumentationen
tests: Automatisierte Tests

### 3.2 Wichtige Dateien
- main.py – Definition und Verarbeitung der API-Endpunkte
- booking_logic.py – Zentrale Buchungslogik und Validierungsfunktionen
- models.py – Datenmodelle und Eingabevalidierung
- frontend/app.js – Interaktionen und Benutzeroberfläche
- frontend/api.js – Kommunikation mit der API
- frontend/serve.py – Lokaler Frontend-Server mit Proxy-Funktion

---

## 4. Systemarchitektur

### 4.1 Übersicht

Envion Booking basiert auf einer dreischichtigen Architektur, bestehend aus Frontend, Backend und relationaler MySQL-Datenbank.
Das Frontend stellt die Benutzeroberfläche bereit und ermöglicht die Buchung sowie die Verwaltung von Terminen, Mitarbeitenden und Dienstleistungen.

Das Backend wurde mit Python und FastAPI entwickelt. Es stellt REST-API-Endpunkte bereit, verarbeitet eingehende Anfragen und führt die Geschäftslogik aus. Dazu gehören insbesondere die Prüfung von Arbeitszeiten, Abwesenheiten, Mitarbeiterzuordnungen und Terminüberschneidungen.
Die MySQL-Datenbank dient der persistenten Speicherung und Verwaltung der Systemdaten.

Durch die Trennung der Komponenten können Benutzeroberfläche, Geschäftslogik und Datenhaltung weitgehend unabhängig voneinander weiterentwickelt werden.

### 4.2 Kommunikation

Die Kommunikation zwischen Frontend und Backend erfolgt über HTTP-Anfragen an die REST-API. Die Daten werden überwiegend im JSON-Format übertragen.

Bei einer Terminbuchung übermittelt das Frontend die erforderlichen Buchungsinformationen an den Endpunkt `POST /termine`.

Das Backend verarbeitet die Anfrage und prüft zunächst, ob der Kunde, die gewünschte Dienstleistung und der zugeordnete Mitarbeiter gültig sind. Anschließend werden die Arbeitszeiten, Abwesenheiten und bereits bestehenden Termine berücksichtigt.
Hierfür führt das Backend entsprechende SQL-Abfragen in der MySQL-Datenbank aus.
Wenn alle Buchungsbedingungen erfüllt sind, wird der Termin in der Datenbank gespeichert. Anschließend sendet das Backend eine HTTP-Antwort an das Frontend.

Bei ungültigen Anfragen oder Buchungskonflikten wird eine entsprechende Fehlermeldung zurückgegeben.

### 4.3 Verantwortlichkeiten

Frontend:

Das Frontend übernimmt die Darstellung der Benutzeroberfläche, die Erfassung von Benutzereingaben und die Kommunikation mit der REST-API. Es zeigt verfügbare Termine, Dienstleistungen und Mitarbeitende an und verarbeitet die vom Backend zurückgegebenen Antworten.

Backend:

Das Backend ist für die zentrale Geschäftslogik und die serverseitige Validierung verantwortlich.
Es überprüft unter anderem die Gültigkeit der übermittelten Daten, die Zuordnung zwischen Mitarbeitenden und Dienstleistungen, die Einhaltung der Arbeitszeiten sowie mögliche Terminüberschneidungen und Abwesenheiten.
Außerdem übernimmt das Backend die Kommunikation mit der Datenbank und die Durchführung von Datenbanktransaktionen.

Lokaler Proxy:

Der lokale Entwicklungsproxy leitet API-Anfragen des Frontends an den Backendserver weiter. Dadurch wird die Kommunikation zwischen den beiden Komponenten während der Entwicklung vereinfacht.

Geschäftslogische Prüfungen und sicherheitsrelevante Entscheidungen werden nicht dem lokalen Proxy überlassen.


## 5. Datenbankdesign

### 5.1 Verwendete Tabellen

Die Datenbank von Envion Booking besteht aus mehreren relational miteinander verknüpften Tabellen.

kunden: Speichert die für die Kundenverwaltung und Terminbuchung benötigten Kundendaten.

services: Enthält die angebotenen Dienstleistungen einschließlich ihrer Bezeichnung, Dauer und ihres Preises.

mitarbeiter: Speichert die Mitarbeitenden des Unternehmens sowie Informationen über ihren Aktivitätsstatus.

mitarbeiter_services: Bildet die Zuordnung zwischen Mitarbeitenden und Dienstleistungen ab. Dadurch kann ein Mitarbeiter mehrere Dienstleistungen anbieten und eine Dienstleistung mehreren Mitarbeitenden zugeordnet werden.

arbeitszeiten: Definiert die regulären Arbeitszeiten der Mitarbeitenden und dient als Grundlage für die Ermittlung verfügbarer Buchungszeiten.

abwesenheiten: Speichert Zeiträume, in denen Mitarbeitende nicht für Terminbuchungen verfügbar sind, beispielsweise aufgrund von Urlaub oder Pausen.

termine: Enthält die gebuchten Termine einschließlich der Verknüpfungen zu Kunden, Mitarbeitenden und Dienstleistungen sowie Startzeit, Endzeit, Status und gespeichertem Preis zum Buchungszeitpunkt (`preis_snapshot`).

### 5.2 Beziehungen

Die Tabellen sind durch Primär- und Fremdschlüssel miteinander verknüpft.
Zwischen Kunden und Terminen besteht eine 1:n-Beziehung, da ein Kunde mehrere Termine buchen kann, während jeder Termin einem bestimmten Kunden zugeordnet ist.

Zwischen Mitarbeitenden und Terminen besteht ebenfalls eine 1:n-Beziehung. Ein Mitarbeiter kann mehrere Termine übernehmen, während jeder Termin einem bestimmten Mitarbeiter zugeordnet ist.
Eine Dienstleistung kann in mehreren Terminen verwendet werden. Jeder Termin verweist auf eine bestimmte Dienstleistung.

Zwischen Mitarbeitenden und Dienstleistungen besteht eine n:m-Beziehung, die über die Zwischentabelle `mitarbeiter_services` umgesetzt wird.

Arbeitszeiten und Abwesenheiten sind den jeweiligen Mitarbeitenden zugeordnet. Sie werden bei der Ermittlung verfügbarer Termine berücksichtigt.

### 5.3 Datenintegrität

Zur Sicherstellung der Datenintegrität verwendet Envion Booking relationale Datenbankmechanismen und zusätzliche Prüfungen innerhalb der Geschäftslogik.

Primärschlüssel:

Primärschlüssel dienen der eindeutigen Identifikation einzelner Datensätze. Die Zwischentabelle `mitarbeiter_services` verwendet einen zusammengesetzten Primärschlüssel aus `mitarbeiter_id` und `service_id`, um doppelte Zuordnungen zu verhindern.

Fremdschlüssel:

Fremdschlüssel stellen Beziehungen zwischen den Tabellen her. Beispielsweise verweisen die Datensätze der Tabelle `termine` auf die zugehörigen Kunden, Mitarbeitenden und Dienstleistungen.

Constraints:

Datenbank-Constraints schränken zulässige Werte und Beziehungen ein. Beispielsweise verhindert eine `NOT NULL`-Bedingung bei `preis_snapshot`, dass ein Termin ohne gespeicherten Preis angelegt wird.
Serverseitige Validierung:
Zusätzlich überprüft das Backend vor einer Terminbuchung, ob die beteiligten Datensätze gültig sind, die gewünschte Dienstleistung dem Mitarbeiter zugeordnet wurde und der Termin innerhalb der regulären Arbeitszeiten liegt.

Abwesenheiten und bereits bestehende Termine werden ebenfalls geprüft, um unzulässige Buchungen zu verhindern.

Transaktionen:

Die Durchführung einer Buchung erfolgt innerhalb einer Datenbanktransaktion. Erfolgreiche Änderungen werden mit `COMMIT` bestätigt. Bei Fehlern soll die Transaktion durch `ROLLBACK` zurückgesetzt werden, sodass keine unvollständigen Buchungsvorgänge bestehen bleiben.


## 6. Buchungslogik

### 6.1 Ablauf einer Terminbuchung
Die Funktion `buche_termin()` bildet den zentralen Bestandteil der Buchungslogik von Envion Booking.

Sie nimmt die erforderlichen Buchungsparameter entgegen und führt mehrere Validierungsschritte durch, bevor ein Termin in der Datenbank gespeichert wird.

Dabei werden die Existenz des Kunden und der Dienstleistung, die Mitarbeiterzuordnung, die Arbeitszeiten, mögliche Abwesenheiten und zeitliche Überschneidungen mit bestehenden Terminen überprüft.

Nur wenn alle erforderlichen Prüfungen erfolgreich abgeschlossen wurden, wird der Termin gespeichert und das Buchungsergebnis zurückgegeben.

### 6.2 Validierung von Kunden und Dienstleistungen

Überprüfe mit Selektionsabfrage, ob Kunde existiert. Werfe exception ValueError, wenn Kunde nicht existiert. 
Das Sytem zielt darauf ab, Kunden zu hinterlegen und diese kriegen eine Kundennummer beziehungsweise werden in der Datenbank gespeichert. 

Anschließend wird überprüft, ob die ausgewählte Dienstleistung existiert. Aus dem entsprechenden Datensatz werden die benötigten Informationen, insbesondere die Dauer und der Preis der Dienstleistung, ausgelesen.

Diese Informationen werden für die weitere Berechnung und Speicherung des Termins benötigt.

### 6.3 Validierung der Dienstleistung und Preisermittlung
 
Der Preis der ausgewählten Dienstleistung wird zum Zeitpunkt der Buchung aus der Datenbank ausgelesen.

Dieser Wert wird als `preis_snapshot` im Termindatensatz gespeichert.

Dadurch bleibt der ursprünglich gebuchte Preis erhalten, auch wenn der Preis der Dienstleistung zu einem späteren Zeitpunkt geändert wird.

Dies ermöglicht die historische Nachvollziehbarkeit des vereinbarten Buchungspreises.


### 6.4 Mitarbeiter & Servicezuordnung prüfen

Für Nutzer von Envion Booking, die verschiedene Dienstleistungen auf unterschiedliche Mitarbeiter verteilen, ordnet und prüft diese Methode die Zuordnung des Mitarbeiters mit der Dienstleistung zu, um eine falsche Buchung zu verhindern. 

Zudem ist bei diesem Punkt eine Validierung der Aktivität des Mitarbeiters implementiert. So ist es nicht möglich einen Termin bei unaktiven Mitarbeitern zu buchen. 


### 6.5 Berechnung der Terminendzeit

Diese Funktion berechnet das Ende der Termine und gibt diesen Wert zurück, um berechnungen zur Termin-/Abwesenheits überschneidung durchführne zu können. 


### 6.6 Prüfung von Arbeitszeiten und Abwesenheiten

Vor der Speicherung eines Termins wird überprüft, ob dieser innerhalb der hinterlegten Arbeitszeiten des ausgewählten Mitarbeiters liegt.
Dazu werden die Arbeitszeiten über die entsprechende Datenbankabfrage geladen und mithilfe der Funktion `liegt_in_arbeitszeit()` mit der gewünschten Start- und Endzeit verglichen.

Anschließend werden die eingetragenen Abwesenheiten des Mitarbeiters geladen und auf zeitliche Überschneidungen mit dem gewünschten Termin überprüft.

Liegt der Termin außerhalb der Arbeitszeit oder überschneidet er sich mit einer hinterlegten Abwesenheit, wird die Buchung abgelehnt.
Dadurch wird verhindert, dass Termine außerhalb der regulären Arbeitszeiten oder während eingetragener Abwesenheiten entstehen.

### 6.7 Prüfung auf Terminüberschneidungen

Um Doppelbuchungen zu verhindern, werden bereits bestehende Termine des ausgewählten Mitarbeiters aus der Datenbank geladen.

Anschließend wird mithilfe der Funktion `überschneiden_sich()` überprüft, ob sich der gewünschte Termin zeitlich mit einem bestehenden Termin überschneidet.
Die Prüfung verwendet folgende Bedingung:

`start_a < ende_b and ende_a > start_b`

Sind beide Bedingungen erfüllt, liegt eine zeitliche Überschneidung vor.
Endet ein Termin genau zu dem Zeitpunkt, an dem ein anderer beginnt, liegt keine Überschneidung vor.

Wird eine Kollision festgestellt, wird die neue Buchung abgelehnt.

### 6.8 Speicherung des Termins (Transaktionsgestützt)

Nach erfolgreichem Abschluss aller Validierungsschritte wird der neue Termin mithilfe einer SQL-INSERT-Anweisung in der Tabelle `termine` gespeichert.
Dabei werden unter anderem die Kunden-ID, Mitarbeiter-ID, Service-ID, Startzeit, Endzeit, der Buchungsstatus und der gespeicherte Dienstleistungspreis (`preis_snapshot`) übergeben.

Die neu erzeugte Termin-ID wird anschließend mithilfe von `cursor.lastrowid` ausgelesen.
Die Speicherung erfolgt innerhalb einer Datenbanktransaktion. Mit `commit()` werden die Änderungen dauerhaft bestätigt.

Bei einem Fehler muss die Transaktion entsprechend zurückgesetzt werden, damit keine unvollständige Buchungsoperation bestehen bleibt.
Der vollständige Schutz vor konkurrierenden Buchungsanfragen ist gesondert zu überprüfen.


### 6.9 Buchungsbestätigung

Nach erfolgreicher Speicherung gibt die Buchungsfunktion die relevanten Informationen des erstellten Termins zurück.
Dazu gehören insbesondere die Termin-ID, Kunden-ID, Mitarbeiter-ID, Service-ID, Startzeit, Endzeit und der Buchungsstatus.
Diese Rückgabewerte ermöglichen es der API, dem Frontend die erfolgreiche Buchung zu bestätigen und die entsprechenden Termindaten anzuzeigen.

Zusätzlich können die zurückgegebenen Informationen für manuelle API-Tests über die Swagger-Oberfläche verwendet werden.

### Wichtige Merkmale:

Die Funktion `buche_termin()` verwendet eine zentrale Datenbankverbindung, über die ein Cursor für die Ausführung der SQL-Anweisungen bereitgestellt wird.
Der Cursor wird an die verschiedenen Hilfsfunktionen übergeben, die Datenbankabfragen durchführen.
Dadurch können die beteiligten Funktionen innerhalb derselben Datenbankverbindung und Transaktion arbeiten, ohne jeweils eine eigene Verbindung herstellen zu müssen.

Die übergeordnete Buchungsfunktion steuert den Ablauf der Validierungen und die Transaktionsverarbeitung. Die Hilfsfunktionen übernehmen einzelne Aufgaben wie das Laden von Arbeitszeiten, Abwesenheiten und bestehenden Terminen.
Diese Struktur ermöglicht eine Trennung zwischen dem zentralen Buchungsprozess und den einzelnen Prüf- beziehungsweise Datenzugriffsfunktionen.

Die Fehlerbehandlung erfolgt über `try`- und `except`-Blöcke. Dabei müssen Datenbankfehler angemessen behandelt, erforderliche Rollbacks ausgeführt und verwendete Ressourcen wieder freigegeben werden.

###  Fehlerbehandlung

---

## 7 Rest-API

### 7.1 Verfügbare Endpunkte


Die REST-API von Envion Booking wurde mit dem Python-Framework FastAPI entwickelt. Sie dient als Schnittstelle zwischen dem Frontend, der Geschäftslogik und der MySQL-Datenbank.

Die API stellt verschiedene HTTP-Endpunkte zur Verfügung, über die Dienstleistungen, Mitarbeiter, Arbeitszeiten, Abwesenheiten und Kunden verwaltet werden können. Hierfür werden die HTTP-Methoden GET, POST, PUT und DELETE eingesetzt.
Ein zentraler Bestandteil ist der Endpunkt `GET /verfuegbare-termine`. Dieser ermittelt anhand des ausgewählten Mitarbeiters, der Dienstleistung und des gewünschten Datums die verfügbaren Startzeiten. Dabei berücksichtigt die Buchungslogik die hinterlegten Arbeitszeiten, bereits bestehende Termine sowie eingetragene Abwesenheiten.

Über den Endpunkt `POST /termine` können neue Buchungen erstellt werden. Die übermittelten Daten werden an die Funktion `buche_termin()` weitergegeben. Dort werden die notwendigen Validierungen durchgeführt. Erst wenn sämtliche Prüfungen erfolgreich abgeschlossen sind, wird der Termin in der Datenbank gespeichert.
Weitere Endpunkte ermöglichen die Zuordnung von Dienstleistungen zu Mitarbeitern sowie die Erstellung und Verwaltung von Arbeitszeiten und Abwesenheiten.

Beim Deaktivieren eines Mitarbeiters wird dieser nicht aus der Datenbank gelöscht. Stattdessen wird dessen Status über das Feld `aktiv` auf `FALSE` gesetzt, sodass bestehende Daten erhalten bleiben.
Die vollständige API-Referenz mit sämtlichen Endpunkten sowie den zugehörigen Request- und Response-Schemata wird automatisch durch FastAPI bereitgestellt und kann während der lokalen Entwicklung unter 
`http://127.0.0.1:8000/docs` eingesehen werden.

### 7.2 Request- und Response-Modelle

Die API verwendet Pydantic-Modelle, um eingehende Daten zu strukturieren und zu validieren.

Dadurch wird beispielsweise geprüft, ob die übermittelten Felder den erwarteten Datentypen entsprechen.

Für die Erstellung eines Termins wird das Modell `TerminErstellen` verwendet. Es enthält folgende Felder:

- `kunde_id`: ID des Kunden.
- `mitarbeiter_id`: ID des ausgewählten Mitarbeiters.
- `service_id`: ID der gewünschten Dienstleistung.
- `start_at`: Gewünschter Beginn des Termins.


Wenn sämtliche Prüfungen erfolgreich sind, wird der Termin in der Datenbank gespeichert.
Die Antwort enthält unter anderem die neu erzeugte Termin-ID, die berechnete Endzeit und den Buchungsstatus.
Die Endzeit wird anhand der in der Datenbank hinterlegten Servicedauer automatisch berechnet.

Die verfügbaren Startzeiten werden anhand der Arbeitszeiten des Mitarbeiters, der Servicedauer, vorhandener Abwesenheiten und bereits gebuchter Termine ermittelt.

### 7.3 Implementierung MySQL-Connector 


Die Kommunikation zwischen dem FastAPI-Backend und der MySQL-Datenbank erfolgt über die Bibliothek `mysql-connector-python`.

Die Datenbankverbindung wird zentral innerhalb der Funktion `datenbank_verbinden()` in `backend/database.py` aufgebaut.

MySQL Connector/Python unterstützt sowohl eine native C-Erweiterung als auch eine Python-basierte Implementierung des Datenbanktreibers.

Für Envion Booking v1.0 wird explizit die Python-basierte Implementierung verwendet:

```python
def datenbank_verbinden():
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=10,
        use_pure=True
    )
```

**Begründung der technischen Entscheidung**

Im Rahmen der Release-Vorbereitung wurde am 26.11.2026 bei der Verwendung der nativen C-Erweiterung auf einem Apple-Silicon-System mit Python 3.13.7 ein Prozessabsturz festgestellt.

Der Absturz trat innerhalb der nativen MySQL-Bibliothek während des Verbindungsaufbaus auf und führte zu einem Segmentation Fault (SIGSEGV).

Durch die explizite Verwendung von `use_pure=True` konnte der betroffene Implementierungspfad umgangen und die Funktionsfähigkeit der Anwendung wiederhergestellt werden.

Die genaue interne Ursache des Absturzes innerhalb der nativen Bibliothek wurde nicht abschließend untersucht.

Die Python-basierte Implementierung wurde für Version 1.0 zugunsten der beobachteten Laufzeitstabilität gewählt. Potenzielle Performanceunterschiede gegenüber der nativen Implementierung wurden bislang nicht quantitativ untersucht.

Eine erneute Evaluierung der nativen Implementierung kann im Rahmen zukünftiger Versionen erfolgen.


## 8. Datenbanktransaktionen

### 8.1 Transaktionsablauf

Bei der Erstellung eines Termins verwendet Envion Booking eine Datenbanktransaktion, um die zusammengehörenden Datenbankoperationen kontrolliert auszuführen.

Die Transaktion wird innerhalb der Funktion `buche_termin()` mithilfe von `verbindung.start_transaction(isolation_level="Read Committed")` gestartet.

Innerhalb der Transaktion werden die erforderlichen Prüfungen durchgeführt. Dazu gehören:

1. Überprüfung der Kunden- und Dienstleistungsdaten.
2. Validierung der Mitarbeiter- und Servicezuordnung.
3. Berechnung der Terminendzeit.
4. Überprüfung der Arbeitszeiten und Abwesenheiten.
5. Prüfung auf Überschneidungen mit bestehenden Terminen.
6. Speicherung der Buchung bei erfolgreicher Validierung.

Die Speicherung erfolgt über eine SQL-INSERT-Anweisung in der Tabelle `termine`. Dabei werden die Kunden-ID, Mitarbeiter-ID, Service-ID, Start- und Endzeit, der Buchungsstatus sowie der Dienstleistungspreis zum Buchungszeitpunkt (`preis_snapshot`) hinterlegt.

Nach erfolgreicher Ausführung wird die Transaktion mit `verbindung.commit()` bestätigt. Tritt ein Fehler auf, können noch nicht bestätigte Datenbankänderungen über `verbindung.rollback()` zurückgenommen werden.

Anschließend werden die verwendeten Datenbankressourcen freigegeben.

Die Verwendung einer Transaktion trägt dazu bei, unvollständige Datenbankänderungen zu vermeiden. Sie gewährleistet jedoch allein noch keinen vollständigen Schutz vor gleichzeitig ausgeführten, kollidierenden Buchungen.

### 8.2 Isolation Level

Für die Terminbuchung wird das Isolation Level `READ COMMITTED` verwendet.

Ein Isolation Level legt fest, in welchem Umfang gleichzeitig ausgeführte Transaktionen die Datenbankänderungen anderer Transaktionen wahrnehmen können.

Bei `READ COMMITTED` lesen gewöhnliche SELECT-Abfragen nur bereits bestätigte Änderungen anderer Transaktionen. Nicht bestätigte Änderungen bleiben für diese Abfragen unsichtbar.

Dadurch werden sogenannte *Dirty Reads* verhindert. Ein Dirty Read würde beispielsweise entstehen, wenn eine Transaktion Daten liest, die eine andere Transaktion verändert, aber noch nicht bestätigt hat.

Allerdings garantiert `READ COMMITTED` nicht, dass zwei aufeinanderfolgende Leseabfragen innerhalb derselben Transaktion identische Ergebnisse liefern. Zwischen den Abfragen kann eine andere Transaktion Änderungen bestätigen.

Deshalb ist das Isolation Level allein nicht ausreichend, um gleichzeitig stattfindende Doppelbuchungen zuverlässig zu verhindern.

### 8.3 Parallele Buchungsanfragen

Parallele Buchungsanfragen entstehen, wenn mehrere Kunden nahezu gleichzeitig versuchen, einen Termin für denselben Mitarbeiter zu buchen.

Dabei besteht das Risiko, dass beide Anfragen zunächst denselben Zeitraum als verfügbar erkennen und anschließend jeweils eine Buchung speichern.

Die aktuelle Buchungslogik verwendet eine Datenbanktransaktion sowie eine SQL-Abfrage mit `SELECT ... FOR UPDATE` zur Sperrung des ausgewählten Kundendatensatzes.

Diese Sperre ermöglicht die Koordination konkurrierender Zugriffe auf denselben Kundendatensatz. Sie bleibt grundsätzlich bis zum Abschluss der Transaktion durch `commit()` oder `rollback()` bestehen.

**Bekannte Einschränkung:** Die Sperre des Kundendatensatzes schützt nicht zuverlässig vor parallelen Buchungen unterschiedlicher Kunden für denselben Mitarbeiter.

Die bisherige Prüfung bestehender Termine erfolgt über eine gewöhnliche SELECT-Abfrage. Eine vollständige Absicherung der Mitarbeiterbelegung gegen konkurrierende Buchungen ist daher noch nicht nachgewiesen.

Für eine spätere Erweiterung ist eine geeignete Sperrstrategie erforderlich, beispielsweise die transaktionsgebundene Sperrung des betreffenden Mitarbeiterdatensatzes vor der Verfügbarkeitsprüfung.

Die Wirksamkeit einer solchen Lösung muss durch automatisierte Tests mit gleichzeitig ausgeführten Buchungsanfragen überprüft werden.

---

## 9. Tests und Qualitätssicherung

### 9.1 Teststrategie

Zur Qualitätssicherung von Envion Booking werden automatisierte Tests sowie manuelle Funktionsprüfungen eingesetzt.

Die automatisierten Tests untersuchen einzelne Funktionen und ausgewählte Komponenten des Systems anhand definierter Eingaben und erwarteter Ergebnisse.

Der Schwerpunkt der selbst entwickelten Pytest-Tests liegt auf der zentralen Buchungslogik. Darüber hinaus existieren weitere automatisierte Tests für Teile des Frontends, des lokalen Proxys und der Backend-Schnittstellen.

Manuelle Tests werden ergänzend eingesetzt, um Buchungsabläufe und die Kommunikation zwischen Benutzeroberfläche und Backend zu überprüfen.

Ziel der Teststrategie ist es, Fehler frühzeitig zu erkennen, die korrekte Verarbeitung von Zeitintervallen sicherzustellen und unerwünschte Änderungen am bestehenden Verhalten zu vermeiden.

### 9.2 Unit-Tests

Die Pytest-Tests der zentralen Buchungslogik befinden sich in der Datei `tests/test_buchungslogik.py`.

Prüfung von Terminüberschneidungen

Die Funktion `überschneiden_sich()` überprüft, ob zwei Zeitintervalle zeitlich miteinander kollidieren.

Die zugrunde liegende Bedingung lautet `start_a < ende_b and ende_a > start_b`.

Die Funktion gibt `True` zurück, wenn eine Überschneidung besteht. Liegen die Termine zeitlich getrennt oder unmittelbar hintereinander, wird `False` zurückgegeben.

Getestet wurden verschiedene Konstellationen, darunter vollständige und teilweise Überschneidungen sowie unmittelbar aneinandergrenzende Termine.

Mithilfe von `pytest.mark.parametrize` können mehrere Testfälle mit unterschiedlichen Eingabewerten und erwarteten Ergebnissen innerhalb einer Testfunktion ausgeführt werden.

**Prüfung der Arbeitszeiten**

Die Funktion `liegt_in_arbeitszeit()` kontrolliert, ob ein Termin vollständig innerhalb eines definierten Arbeitszeitintervalls liegt.

Die Tests berücksichtigen Termine innerhalb der Arbeitszeit sowie Termine, die vor dem Arbeitsbeginn starten oder nach dem Arbeitsende enden.

Zusätzlich werden Grenzfälle geprüft, beispielsweise ein Termin, der genau zum Ende der hinterlegten Arbeitszeit abgeschlossen wird.

**Berechnung der Terminendzeit**

Die Funktion `berechne_terminende()` berechnet anhand der Startzeit und der Dienstleistungsdauer die Endzeit eines Termins.

Die Berechnung erfolgt mithilfe von `timedelta` aus dem Python-Modul `datetime`.

Beginnt beispielsweise ein Termin um 10:30 Uhr und dauert 30 Minuten, ergibt sich eine Endzeit von 11:00 Uhr.

Die Tests überprüfen verschiedene Startzeiten und Termindauern, darunter auch längere Termine mit einer Dauer von 90 Minuten.

**Generierung verfügbarer Startzeiten**

Die Funktion `generiere_startzeiten()` erstellt mögliche Startzeitpunkte innerhalb eines festgelegten Arbeitszeitintervalls.

Dabei berücksichtigt sie die Dauer der ausgewählten Dienstleistung sowie ein definiertes Zeitraster. Standardmäßig beträgt dieses Raster 15 Minuten.

Arbeitet ein Mitarbeiter beispielsweise von 08:00 Uhr bis 15:00 Uhr und dauert eine Dienstleistung 30 Minuten, ist 14:30 Uhr die letzte mögliche Startzeit.

Die Tests überprüfen, ob die Funktion die möglichen Startzeiten korrekt berechnet und die Grenzen des Arbeitszeitintervalls berücksichtigt.


**Konvertierung von Zeitwerten**

Die Funktion `timedelta_zu_time()` dient der Umwandlung von Zeitwerten des Typs `timedelta` in den Datentyp `time`. Dies ist erforderlich, da MySQL Zeitwerte bei der Datenbankabfrage als `timedelta` zurückgeben kann.

Die Funktion berechnet anhand der Gesamtsekunden die entsprechenden Stunden, Minuten und Sekunden.

Die Tests überprüfen die korrekte Umwandlung gültiger Zeitwerte sowie den Umgang mit ungültigen Zeitwerten außerhalb eines Tages. Bei unzulässigen Werten wird eine `ValueError`-Exception ausgelöst.

**Testergebnis**

Am 26.11.2026 bestanden alle 35 Testfälle aus
`tests/test_buchungslogik.py`.

Ergebnis: `35 passed`

Dieses Ergebnis bezieht sich ausschließlich auf die
Tests der zentralen Buchungslogik.

**Laden bestehender Termine**

Die Funktion `lade_bestehende_termine()` lädt bereits vorhandene Termine eines Mitarbeiters aus der Datenbank. Die zurückgegebenen Termine dienen als Grundlage für die Prüfung zeitlicher Überschneidungen und die Ermittlung verfügbarer Startzeiten.

Für die automatisierten Tests werden Datenbankverbindungen und Cursor mithilfe von Mock-Objekten simuliert. Dadurch kann das Verhalten der Funktion unabhängig von einer tatsächlich bestehenden MySQL-Verbindung überprüft werden.

Die Tests berücksichtigen insbesondere:

- Die korrekte Übergabe der SQL-Abfrageparameter.
- Die Verwendung eines bereits bereitgestellten Cursors.
- Die Beibehaltung extern verwalteter Datenbankressourcen.
- Die Freigabe eigenständig erzeugter Datenbankressourcen.
- Die Freigabe verwendeter Ressourcen bei auftretenden Exceptions.

Die Tests überprüfen das Verhalten der Funktion auf Unit-Test-Ebene. Die tatsächliche Ausführung der SQL-Abfragen innerhalb einer MySQL-Datenbank ist nicht Bestandteil dieser Tests.

**Bisheriges Testergebnis**

Zum Entwicklungsstand vom 26.11.2026 wurden insgesamt 35 Pytest-Testfälle erfolgreich ausgeführt.

Ergebnis: `35 passed`

Dieses Ergebnis bezieht sich ausschließlich auf die ausgeführten Testfälle und stellt keine vollständige Überprüfung aller Systemkomponenten dar.



### 9.3 Frontend-, Proxy- und API-Vertragstests

Am 26.11.2026 bestanden unter macOS 27.2.1 mit Python 3.13.7 alle **62 von 62** Testmethoden aus `frontend/tests/test_frontend.py`. Es gab keine Fehlschläge, Fehler oder übersprungenen Fälle.

- **12 ServerTests** prüfen den lokalen HTTP-Proxy mit einem simulierten Backend, einschließlich Dateiauslieferung, API-Weiterleitung und Fehlerantworten.
- **48 JavaScriptTests** prüfen mit JavaScriptCore und simulierten Browser- und Netzwerkschnittstellen unter anderem Buchungen, Terminverwaltung, Arbeitszeiten, Abwesenheiten und tägliche Pausen.
- **2 SourceContractTests** gleichen Proxy-Pfade und die Felder des Buchungsmodells mit dem FastAPI-Quellcode ab.

Die 35 Pytest-Fälle der zentralen Buchungslogik bestanden separat. Der Frontend-Lauf benötigt lokale Ports. Ohne ladbares macOS-Framework werden die 48 JavaScriptTests übersprungen. Einzelheiten und der Kontrolllauf aus einer verschobenen Quellkopie stehen im [Testbericht](testing.md).

Zusätzlich wurden während der Entwicklung manuelle Funktionstests durchgeführt.

Dazu gehören insbesondere:

- Erfolgreiche Terminbuchungen.
- Ablehnung überlappender Termine.
- Prüfung eingetragener Abwesenheiten.
- Ablehnung unzulässiger Mitarbeiter-Service-Kombinationen.
- Ermittlung verfügbarer Startzeiten.
- Überprüfung der API-Antworten über Swagger.

Automatisierte Tests und manuelle Prüfungen ergänzen sich. Allerdings ersetzen simulierte Datenbankzugriffe keine vollständigen Integrationstests mit einer echten Datenbank.

### 9.4 Testausführung

Die automatisierten Tests werden über das Terminal im Hauptverzeichnis des Projekts ausgeführt.

Für die Pytest-Tests wird zunächst die virtuelle Python-Umgebung aktiviert. Anschließend kann folgende Anweisung verwendet werden:

`python -m pytest tests/test_buchungslogik.py -v`

Die Option `-v` aktiviert eine ausführlichere Ausgabe, in der die einzelnen Testfälle und ihre Ergebnisse angezeigt werden.

Erfolgreiche Tests werden mit `PASSED` und fehlgeschlagene Tests mit `FAILED` gekennzeichnet. Bei einem Fehlschlag stellt Pytest zusätzliche Informationen zur Fehlerursache bereit.

Die weiteren Frontend- und Proxytests können über folgenden Befehl ausgeführt werden:

`python3 -B frontend/tests/test_frontend.py -v`

Diese Tests verwenden teilweise betriebssystemspezifische Komponenten. Insbesondere können bestimmte JavaScript-Tests auf anderen Betriebssystemen übersprungen werden.

Bei der Auswertung ist deshalb neben der Anzahl erfolgreicher Tests auch auf übersprungene oder fehlgeschlagene Testfälle zu achten.

### 9.5 Bekannte Testlücken

**Datenzugriffsfunktionen und erweiterte Buchungslogik**

Weitere automatisierte Tests sind insbesondere für folgende Funktionsbereiche vorgesehen:

- Laden hinterlegter Arbeitszeiten.
- Laden eingetragener Abwesenheiten.
- Ermittlung tatsächlich verfügbarer Startzeiten unter Berücksichtigung bestehender Termine und Abwesenheiten.
- Ermittlung geeigneter Mitarbeitender für eine ausgewählte Dienstleistung.
- Vollständiger Ablauf der Funktion `buche_termin()` einschließlich Validierung, Speicherung und Transaktionsverarbeitung.

Die Erweiterung dieser Testabdeckung ist für zukünftige Versionen von Envion Booking vorgesehen.

### Parallele Buchungsanfragen

Die gleichzeitige Erstellung überlappender Termine durch unterschiedliche Kunden wurde noch nicht ausreichend durch automatisierte Parallelitätstests abgesichert.

Insbesondere muss überprüft werden, ob konkurrierende Datenbanktransaktionen unter bestimmten Bedingungen zu einer Doppelbuchung führen können.

### Datenbankintegration

Die vollständige Buchungskette einschließlich Datenbankzugriffen, Transaktionsverarbeitung, INSERT-Anweisungen und Rollback-Verhalten benötigt zusätzliche automatisierte Integrationstests mit einer isolierten Testdatenbank.

### API-Validierung

Für die REST-Endpunkte sind weitere systematische Tests vorgesehen, insbesondere für ungültige Anfragen, fehlerhafte Eingabedaten und erwartete HTTP-Statuscodes.

### Zeitliche Randfälle

Zusätzliche Tests sollen unter anderem untersuchen, ob Termine und Abwesenheiten, die unmittelbar aneinandergrenzen, korrekt behandelt werden.

### Mitarbeiter- und Servicezuordnung

Die Ablehnung ungültiger Mitarbeiter-Service-Kombinationen sowie deaktivierter Mitarbeitender soll durch weitere automatisierte Tests abgesichert werden.

### Browser- und Systemtests

Für die vollständigen Buchungsabläufe sind zusätzliche Tests unter realistischen Bedingungen sinnvoll, insbesondere mit echten Browsern und unterschiedlichen Bildschirmgrößen.

Die bisherigen Testergebnisse zeigen, dass die überprüften Funktionen die definierten Testfälle erfolgreich durchlaufen. Sie ersetzen jedoch keine vollständige Absicherung für einen öffentlichen oder kommerziellen Produktivbetrieb.




## 10. Installation und lokale Ausführung

Beschreibung der Schritte, um Envion Booking zu starten. 

### 10.1 Voraussetzungen

Für die lokale Ausführung von Envion Booking werden Python, MySQL und die benötigten Python-Bibliotheken vorausgesetzt.

Das Projekt verwendet eine virtuelle Python-Umgebung (`.venv`), um die projektspezifischen Abhängigkeiten zu verwalten.

Die MySQL-Datenbank muss eingerichtet und erreichbar sein. Außerdem müssen die erforderlichen Datenbanktabellen bereits existieren.

Das Frontend basiert auf HTML, CSS und Vanilla JavaScript. Ein zusätzliches Frontend-Framework oder ein Build-Prozess wird nicht benötigt.

### 10.2 Konfiguration

Die Datenbankkonfiguration von Envion Booking erfolgt über Umgebungsvariablen in der Datei `.env` im Hauptverzeichnis des Projekts.

Für die Verbindung mit MySQL werden folgende Variablen benötigt:

- `DB_HOST`: Adresse des MySQL-Servers
- `DB_USER`: Benutzername des Datenbankbenutzers
- `DB_PASSWORD`: Passwort des Datenbankbenutzers
- `DB_NAME`: Name der Datenbank

Im Hauptverzeichnis wird eine Datei `.env.example` bereitgestellt. Sie enthält die erforderlichen Variablennamen, jedoch keine vertraulichen Zugangsdaten.

Nach dem Klonen des Repositories wird die Konfigurationsvorlage kopiert:

```bash
cp .env.example .env
```

Anschließend werden die eigenen Datenbankzugangsdaten eingetragen.

Das Datenbankschema wird über die Datei `datenbank/schema.sql` bereitgestellt. Es enthält keine Entwicklungs- oder Kundendaten.

Die tatsächliche `.env`-Datei wird durch `.gitignore` vom Versionsmanagement ausgeschlossen.

### 10.3 Backend starten

Das Backend wird lokal über den ASGI-Server Uvicorn gestartet.

Dazu wird im Terminal zunächst in das Hauptverzeichnis des Projekts gewechselt.

Anschließend wird das Backend mit folgendem Befehl gestartet:

.venv/bin/python -m uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

Der Parameter `--reload` sorgt dafür, dass der Entwicklungsserver nach Änderungen am Python-Code automatisch neu gestartet wird.
Über `--host 127.0.0.1` wird der Server ausschließlich an die lokale Rechneradresse gebunden.
Der Parameter `--port 8000` definiert den Port, über den die API erreichbar ist.

Nach erfolgreichem Start steht das Backend unter `http://127.0.0.1:8000` zur Verfügung.



### 10.4 Frontend starten

Das Frontend wird über den lokalen Python-Server `frontend/serve.py` bereitgestellt.
Dazu wird ein zweites Terminal im Hauptverzeichnis des Projekts geöffnet.

Der Frontend-Server wird mit folgendem Befehl gestartet:

python3 frontend/serve.py

Nach dem Start ist die Anwendung unter folgenden lokalen Adressen erreichbar:
- Startseite: `http://127.0.0.1:3000/`
- Terminbuchung: `http://127.0.0.1:3000/#book`
- Verwaltungsoberfläche: `http://127.0.0.1:3000/#admin`

Der Frontend-Server stellt die Benutzeroberfläche bereit und leitet freigegebene API-Anfragen über einen lokalen Proxy an das FastAPI-Backend weiter.
Die Daten werden aus dem Backend abgerufen. Änderungen und Buchungen werden in der angebundenen Datenbank gespeichert.

Der lokale Frontend-Server ist ausschließlich für die Entwicklungsumgebung vorgesehen und ersetzt keinen abgesicherten Produktionsserver.

### 10.5 API-Dokumentation aufrufen

FastAPI stellt automatisch eine interaktive API-Dokumentation über Swagger UI bereit.
Diese ist bei laufendem Backend unter folgender Adresse erreichbar:

`http://127.0.0.1:8000/docs`

Über die Swagger-Oberfläche können die verfügbaren API-Endpunkte eingesehen und manuell getestet werden.
Dabei können HTTP-Anfragen mit den erforderlichen Parametern und JSON-Daten ausgeführt werden.
Die zurückgegebenen HTTP-Statuscodes und Antwortdaten ermöglichen eine erste Überprüfung des API-Verhaltens und unterstützen die Fehlersuche.

Da die Anwendung mit einer echten Entwicklungsdatenbank verbunden ist, können schreibende API-Aufrufe Daten dauerhaft verändern. Tests sollten deshalb möglichst mit isolierten Testdaten beziehungsweise einer separaten Testdatenbank durchgeführt werden.

---

## 11. Bekannte Einschränkungen und Weiterentwicklung

- Keine Authentifizierung und Autorisierung
- Keine Stornierungsfunktion
- Keine Chat Funktion
- Kein Mitarbeiter Dashboard, nur Admin Dashboard 



### 11.1 Nebenläufigkeit
Noch zu überprüfender Schutz vor parallelen Doppelbuchungen.

### 11.2 Datenschutz und Sicherheit

Aktuell enthält die Buchungssoftware keinerlei Schutz gegen unbefugtem Zugriff oder Datenlecks. 
Die Software ist nicht für den Kommerziellen einsatz entwickelt. 
Envion Booking ist ausschließlich als Entwicklungs- und Demonstartionsprojekt vorgesehen. 

### 11.3 Geplante Erweiterungen
- Sichere Kundenverifizierung
- Authentifizierte Verwaltungsoberfläche
- Terminänderung und Stornierung
- Verbesserte Transaktions- und Konfliktsicherheit
- Deployment und Produktionskonfiguration
- Einsicht in Termine über Mitarbeiter Zugang (eigenes Dashboard mit Terminen)



