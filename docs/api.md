# REST-API – Envion Booking

## 1. Übersicht

Envion Booking stellt eine REST-API zur Kommunikation zwischen Frontend und Backend bereit.

Die API wurde mit Python und FastAPI entwickelt.

Über HTTP-Anfragen können Daten abgerufen, erstellt und verändert werden.

Die API unterstützt unter anderem die Verwaltung von:

- Dienstleistungen
- Mitarbeitenden
- Mitarbeiter-Service-Zuordnungen
- Arbeitszeiten
- Abwesenheiten
- Terminen

## 2. Interaktive API-Dokumentation

FastAPI stellt eine automatisch generierte interaktive API-Dokumentation über Swagger UI bereit.

Bei lokal laufendem Backend ist diese standardmäßig unter folgender Adresse erreichbar:

`http://127.0.0.1:8000/docs`

Dort können die implementierten Endpunkte, HTTP-Methoden und Parameter eingesehen werden. 

Zusätzlich steht standardmäßig die OpenAPI-Spezifikation unter folgender Adresse zur Verfügung:

`http://127.0.0.1:8000/openapi.json`

Anzumerken ist hierbei, dass die genannten Adressen voraus setzen , dass FastAPI auf Port 8000 läuft und die Dokumentationsendpunkte nicht deaktiviert wurden.

## 3. HTTP-Methoden

Die API verwendet HTTP-Methoden entsprechend ihrer jeweiligen Aufgabe.

GET: Daten abrufen, beispielsweise verfügbare Termine.

POST: Neue Datensätze erstellen, beispielsweise eine Buchung.

PUT: Bestehende Datensätze vollständig aktualisieren. 

PATCH: Einzelne Eigenschaften gezielt ändern. 

DELETE: Datensätze entfernen beziehungsweise deaktivieren.

## 4. Beispiel einer vollständigen Terminbuchung

Der Buchungsvorgang besteht aus der Ermittlung der Verfügbarkeit und der anschließenden Erstellung eines Termins.

### 4.1 Verfügbare Startzeiten abrufen

Das Frontend ruft die verfügbaren Termine über folgenden Endpunkt ab:

`GET /verfuegbare-termine`

Dabei werden der Mitarbeiter, die Dienstleistung und das gewünschte Datum angegeben.

Beispiel einer Anfrage:

```http
GET /verfuegbare-termine?mitarbeiter_id=1&service_id=2&datum=2026-12-03
```

Das Backend berücksichtigt dabei unter anderem:

- Arbeitszeiten des Mitarbeiters
- Dauer der ausgewählten Dienstleistung
- Bereits vorhandene Termine
- Eingetragene Abwesenheiten
- Mitarbeiter-Service-Zuordnung
- Tägliche gemeinsame Pausen

Anschließend werden die verfügbaren Startzeiten zurückgegeben.

Das genaue Antwortformat kann der Swagger-Dokumentation entnommen werden.

### 4.2 Termin erstellen

Nach Auswahl eines verfügbaren Zeitpunkts sendet das Frontend eine Buchungsanfrage an:

`POST /termine`

Eine Buchung benötigt folgende fachliche Informationen:

- Kunde
- Mitarbeiter
- Dienstleistung
- Gewünschter Startzeitpunkt

Die interne Funktion `buche_termin` verarbeitet diese Angaben.

Der konkrete HTTP-Request-Body ist anhand des aktuellen FastAPI-Schemas zu prüfen.

Ein fachliches Beispiel wäre:

```json
{
  "kunde_id": 1,
  "mitarbeiter_id": 1,
  "service_id": 2,
  "start_at": "2026-12-03T10:00:00"
}
```

Dieses JSON illustriert die benötigten Informationen. Feldnamen, Datentypen und Request-Struktur müssen vor Veröffentlichung mit Swagger abgeglichen werden.

### 4.3 Serverseitige Prüfung

Nach Eingang einer Buchungsanfrage kontrolliert das Backend die Voraussetzungen.

Dazu gehören:

1. Existenz des Kunden
2. Existenz der Dienstleistung
3. Aktivierungsstatus des Mitarbeiters
4. Gültige Mitarbeiter-Service-Zuordnung
5. Berechnung der Endzeit
6. Einhaltung der Arbeitszeiten
7. Prüfung relevanter Abwesenheiten
8. Prüfung bestehender Termine auf Überschneidung

Bei erfolgreicher Prüfung wird die Buchung in der Datenbank gespeichert.

Die Buchung erhält unter anderem eine Startzeit, eine Endzeit, einen Status und einen gespeicherten Preis.

### 4.4 Fehlerhafte Buchung

Falls eine Voraussetzung nicht erfüllt ist, wird die Buchung abgelehnt.

Typische fachliche Fehler sind:

- Mitarbeiter bietet die Dienstleistung nicht an
- Termin liegt außerhalb der Arbeitszeiten
- Termin überschneidet sich mit einer Abwesenheit
- Termin überschneidet sich mit einer bestehenden Buchung

Diese Prüfungen werden serverseitig durchgeführt.

Das Frontend darf sich nicht ausschließlich auf zuvor angezeigte freie Startzeiten verlassen.

## 5. HTTP-Statuscodes und Fehlerbehandlung

Die API sollte geeignete HTTP-Statuscodes verwenden, um das Ergebnis einer Anfrage zu beschreiben.

Relevante Statuscodes sind:

200 OK: Die Anfrage wurde erfolgreich verarbeitet.

201 Created: Eine neue Ressource wurde erfolgreich erstellt.

400 Bad Request: Die Anfrage ist fachlich oder syntaktisch fehlerhaft.

404 Not Found: Die angeforderte Ressource existiert nicht.

409 Conflict: Die Anfrage steht in Konflikt mit dem aktuellen Datenzustand, beispielsweise bei einer bereits belegten Startzeit.

422 Unprocessable Entity: Die übermittelten Daten entsprechen nicht dem erwarteten Validierungsschema.

500 Internal Server Error: Bei der serverseitigen Verarbeitung ist ein unerwarteter Fehler aufgetreten.

Die Statuscodes beschreiben die vorgesehene beziehungsweise übliche HTTP-Semantik. Nicht alle genannten Codes sind zwangsläufig bereits im Backend implementiert.

Die tatsächlichen Statuscodes müssen über Swagger oder automatisierte API-Tests bestätigt werden.

## 6. Authentifizierung und Autorisierung

Der aktuelle Entwicklungsstand besitzt noch keine vollständig implementierte Zugriffskontrolle für den kommerziellen Betrieb.

Das bedeutet insbesondere, dass Verwaltungsfunktionen nicht ohne zusätzliche Absicherung öffentlich zugänglich gemacht werden dürfen.

Für eine produktive Version sind folgende Maßnahmen vorgesehen:

- Authentifizierung von Benutzern
- Autorisierung anhand definierter Rollen
- Schutz administrativer Endpunkte
- Trennung von Kunden- und Verwaltungsrechten
- Sichere Verwaltung von Zugangsdaten und Sitzungen

Die fehlende Zugriffskontrolle stellt eine bekannte Einschränkung des aktuellen Entwicklungsstandes dar.


## 7. Weiterführende Informationen

Die technische Architektur wird in `docs/architecture.md` beschrieben.

Informationen zur Datenbank befinden sich in `docs/database.md`.

Die Teststrategie wird in `docs/testing.md` dokumentiert.

Die automatisch generierte Swagger-Dokumentation bleibt die Referenz für die tatsächlich implementierten API-Endpunkte und deren Request- und Response-Schemas.

## 8. Terminliste und tägliche Pausen (18.11.2026)

### GET /termine

Liefert alle gespeicherten Termine, absteigend nach `start_at` und `id` sortiert.
Es gibt keinen Datums-, Mitarbeiteraktivitäts- oder Statusfilter und derzeit
keine Pagination. Eine leere Datenbank liefert `[]`.

Jeder Eintrag enthält `id`, `kunde_id`, `mitarbeiter_id`, `service_id`, `start_at`,
`ende_at`, `status`, `preis_snapshot`, `kunde_name`, `mitarbeiter_name` und
`service_name`. Namen stammen aus den aktuell verknüpften Stammdaten; der Preis
ist der bei Buchung gespeicherte Wert. Es werden keine Kunden-E-Mail-Adressen
zurückgegeben. Der Endpunkt ist für die lokale Verwaltung vorgesehen und besitzt
wie die übrigen Verwaltungsendpunkte noch keine Zugriffskontrolle.

### GET /daily-breaks und PUT /daily-breaks

GET liefert beispielsweise:

```json
{"breaks":[{"start":"12:00","end":"12:30"}],"revision":1}
```

PUT erwartet dasselbe Format mit der zuletzt gelesenen Revision und ersetzt die
vollständige Liste. Die erfolgreiche Antwort enthält die um eins erhöhte Revision.
Eine leere Liste hebt die gemeinsamen Pausen auf. Maximal 50 Pausen, Uhrzeiten
im Format HH:MM, Ende nach Beginn und keine Überschneidungen.

- HTTP 200: erfolgreich gelesen oder gespeichert.
- HTTP 409: veraltete Revision; Dialog erneut öffnen.
- HTTP 422: ungültige Eingaben.
- HTTP 503: Pausenspeicher nicht lesbar oder gesperrt.

`POST /termine` weist Pausenkollisionen mit HTTP 409 zurück;
`GET /verfuegbare-termine` bietet die kollidierenden Zeiten nicht an.
Im Browser werden alle drei Pfade über `/api` aufgerufen.
Der frühere Endpunkt `/frontend-api/daily-breaks` wurde entfernt.

## Termine endgültig löschen

`DELETE /termine/{termin_id}` entfernt den Termindatensatz dauerhaft.
Erfolg: HTTP 204 ohne Antwortkörper. Unbekannte ID: HTTP 404 mit
`detail: "Termin nicht gefunden"`. Es handelt sich nicht um eine Stornierung.

Die Terminliste bietet dafür „Löschen“ mit einem Bestätigungsdialog an.
Nach Erfolg werden Liste und Tageskennzahl aktualisiert sowie zwischengespeicherte
Verfügbarkeiten verworfen. Fehler werden angezeigt. Der lokale Proxy erlaubt
nun auch `/api/termine/{id}`. Der vorhandene Backend-Endpunkt wurde unverändert
übernommen. Tests verwenden ausschließlich Testdaten und ersetzte Datenbankzugriffe.
