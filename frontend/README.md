> Aktueller Nachtrag vom 18.11.2026: Terminliste und serverseitige tägliche Pausen
> sind implementiert. Die folgenden älteren Änderungsabschnitte sind historisch.
> Maßgeblich ist [die Änderungsdokumentation](../docs/aenderungen-2026-11-18.md).
> Backend und Frontend-Server nach dem Update neu starten.

# Envion Booking – Entwicklung und Portfolio

Bestehendes FastAPI-/MySQL-Projekt mit HTML, CSS und Vanilla JavaScript. Das Frontend verwendet ausschließlich echte Backend-Daten, keine lokalen Beispielbuchungen. Farben, Formen, Seitenstruktur und lokal eingebundene Schriften bleiben erhalten. Es gibt kein zusätzliches Framework und keinen Build-Schritt.

**Stand: 10. November 2026.** Diese Überarbeitung verbessert den zusammenhängenden Ablauf, macht das Projekt aber noch nicht zu einer öffentlich betreibbaren kommerziellen Anwendung. Insbesondere fehlen Authentifizierung und Autorisierung.

## Starten und Live-Modus

MySQL muss laufen. Die bestehende Datei `backend/.env` muss `DB_HOST`, `DB_USER`, `DB_PASSWORD` und `DB_NAME` für deine Entwicklungsdatenbank enthalten. Keine Zugangsdaten ins Repository übernehmen.

Im Projektordner `Terminlogik` jeweils ein Terminal öffnen:

```sh
.venv/bin/python -m uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

```sh
python3 frontend/serve.py
```

- Startseite: http://127.0.0.1:3000/
- Buchung: http://127.0.0.1:3000/#book
- Verwaltung: http://127.0.0.1:3000/#admin
- Swagger: http://127.0.0.1:8000/docs

**Der Live-Modus ist immer aktiv.** Es gibt keinen Demo-Umschalter. Buchungen und Verwaltungsänderungen werden tatsächlich gespeichert. „Arbeitsbereich öffnen“ ist ein lokaler Einstieg ohne Passwortschutz, keine Anmeldung.

Falls die virtuelle Umgebung fehlt, werden Python sowie `fastapi`, `uvicorn`, `mysql-connector-python`, `pydantic`, `email-validator` und `python-dotenv` benötigt. Die vorhandene leere `requirements.txt` wurde nicht mit ungeprüften Versionsvorgaben ersetzt; ein reproduzierbar festgeschriebener Abhängigkeitsstand bleibt offen.

Anderer Backend-Port:

```sh
python3 frontend/serve.py --port 3001 --api http://127.0.0.1:8001
```

Der Entwicklungsserver bindet derzeit an `0.0.0.0` und prüft eine lokale Host-Liste, liefert nur öffentliche Frontend-Dateien und leitet freigegebene `/api/*`-Pfade an FastAPI weiter. `.env`, Python-Dateien und Tests werden nicht ausgeliefert. Der Proxy ist kein Produktionsserver und keine Berechtigungsprüfung. Diese Überarbeitung führt keine Migration, Schemaänderung oder automatische Dateninitialisierung aus.

## Änderungen dieser Überarbeitung

### Kundenbuchung ohne interne Kundennummer

1. Dienstleistung auswählen: echte Daten aus `/services`.
2. Zugeordnete Ansprechperson auswählen: `/services/{id}/mitarbeiter`.
3. Datum und eine vom Backend gelieferte freie Startzeit wählen.
4. Name und E-Mail-Adresse eingeben; Auswahl prüfen.
5. Einen neuen Gastkontakt mit `POST /kunden` speichern.
6. Dessen zurückgegebene ID an den unveränderten Buchungs-Endpunkt `POST /termine` übergeben.
7. Die bestätigte Buchung mit Nummer, Datum, Anfang, Ende und Ansprechperson anzeigen. Danach die freien Zeiten neu laden.

Dauer, Preis und Verfügbarkeit stammen aus der API. Das Frontend erzeugt keine eigenen Slots und verändert keine Buchungsregeln. Die Kalenderdatei (ICS) verwendet die bestätigten Termindaten; sie ist kein E-Mail-Versand.

**Neuer, bewusst kleiner Endpunkt:**

```http
POST /kunden
Content-Type: application/json

{"name":"Erika Beispiel","email":"erika@example.com"}
```

Antwort HTTP 201: `{"id":81}`. Der Name wird getrimmt und auf 1–100 Zeichen begrenzt. Die E-Mail wird serverseitig durch `EmailStr` geprüft und auf 150 Zeichen begrenzt. SQL-Werte werden parametrisiert übergeben.

Danach wird der bestehende Vertrag unverändert verwendet:

```json
{
  "kunde_id": 81,
  "mitarbeiter_id": 9,
  "service_id": 7,
  "start_at": "2027-01-12T09:15:00"
}
```

Erwartete Buchungsantwort (HTTP 201):

```json
{
  "termin_id": 101,
  "kunde_id": 81,
  "mitarbeiter_id": 9,
  "service_id": 7,
  "start_at": "2027-01-12T09:15:00",
  "ende_at": "2027-01-12T10:00:00",
  "status": "gebucht"
}
```

Die IDs sind nur Dokumentationsbeispiele. Die Anwendung übernimmt echte IDs und `start_at` exakt aus den Antworten. Ein vom Server bestätigter Preis gehört nicht zu dieser Antwort; angezeigt wird vor dem Buchen der aktuelle Angebotspreis.

### Umgang mit Kundenidentitäten und personenbezogenen Daten

`POST /kunden` legt **immer einen neuen Gastkontakt** an. Es gibt keine Suche nach einer vorhandenen E-Mail, keine Rückgabe eines bestehenden Kunden und keine Aktualisierung fremder Stammdaten. Auch dieselbe E-Mail erzeugt einen neuen Datensatz. Das geprüfte bestehende Schema erlaubt dies ohne Änderung: `kunden.email` ist nicht eindeutig indiziert.

Das Frontend behält nur die ID des gerade selbst angelegten Kontakts im Arbeitsspeicher, um einen abgewiesenen Termin mit unveränderten Kontaktdaten erneut auswählen zu können. Bei geändertem Namen/E-Mail, entferntem Kontakt oder einer weiteren Buchung wird ein neuer Kontakt benötigt. Name und E-Mail geben keinen Zugriff auf bestehende Kundeninformationen oder frühere Buchungen.

Dies ist **keine Identitätsverifizierung**: Fremde E-Mail-Adressen könnten weiterhin angegeben werden. Ein zukünftiges Kundenkonto beziehungsweise eine Zusammenführung bestehender Kontakte benötigt eine nachvollziehbare Verifizierung, beispielsweise eine zeitlich begrenzte, einmal verwendbare E-Mail-Bestätigung, sowie serverseitige Berechtigungen. Solche Sicherheitsfunktionen wurden nicht improvisiert.

Kontaktanlage und Buchung sind zwei separate Requests. Bei Abbruch oder Terminkonflikt können Kontakte ohne Buchung zurückbleiben. Unklare Antworten auf die Kontaktanlage können bei einem erneuten Versuch zusätzliche Kontakte erzeugen; es wurde zu diesem Zeitpunkt noch kein Buchungs-Request gesendet. Automatische Zusammenführung/Löschung findet nicht statt. Aufbewahrungs- und Bereinigungskonzept sowie gegebenenfalls ein atomarer Gastbuchungsvorgang sind vor dem Produktivbetrieb festzulegen.

Kundendaten und Buchungslisten werden nicht in Local Storage gespeichert. In Session Storage steht nur ein Ja/Nein-Marker für einen möglicherweise unklaren Buchungsvorgang. Eingaben und die aktuelle Bestätigung verbleiben im Arbeitsspeicher des Tabs. Betreiberbezogenes Impressum und Datenschutzerklärung fehlen weiterhin; die Hinweise im Buchungsformular ersetzen sie nicht.

### Zusammenhängende Mitarbeitereinrichtung

„Teammitglied einrichten“ führt durch fünf Schritte:

1. Name und optionale E-Mail.
2. Mindestens eine Dienstleistung zuweisen.
3. Wochenarbeitstage aktivieren und jeweils Beginn/Ende eintragen.
4. Optional Pausen oder andere Abwesenheiten für konkrete Datumsintervalle ergänzen.
5. Zusammenfassung prüfen und gemeinsam absenden.

Bis zum letzten Schritt wird nichts gespeichert. Anschließend werden die vorhandenen Endpunkte nacheinander aufgerufen: Mitarbeiter, Zuordnungen, Arbeitszeiten, Abwesenheiten. Es gibt keine neue Transaktions-API. Bestätigte Teilschritte bleiben bei einem Fehler erhalten und werden angezeigt. Der Assistent führt keine automatischen Wiederholungen oder Rollbacks aus. Bei unklarem Ergebnis muss zuerst die Teamübersicht beziehungsweise der gespeicherte Stand geprüft werden.

Bestehende Mitarbeitende lassen sich über „Zeiten & Leistungen“ und „Name, E-Mail und Aktivstatus bearbeiten“ ändern. Der Assistent bietet einen Zeitblock je Wochentag; weitere Zeitblöcke können anschließend in der Verwaltung ergänzt werden. Die Einrichtung verlangt mindestens eine Leistung und einen Arbeitstag, damit ein neuer Mitarbeiter für die Buchung vorbereitet wird. Nachträgliche Änderungen bleiben einzeln möglich.

Pausen verwenden wie andere Abwesenheiten `POST /abwesenheiten` mit `grund: "Pause"` beziehungsweise `"Pause: …"`. Sie gelten ausschließlich für die eingegebenen Daten. **Wiederkehrende Wochenpausen sind damit nicht implementiert.** Arbeitszeiten und Abwesenheiten haben keine PUT/PATCH-Endpunkte; deshalb werden sie ausdrücklich hinzugefügt oder entfernt, nicht verdeckt ersetzt.

### Arbeitszeiten: tatsächlicher SQL-Fehler behoben

Die bisherige Abfrage in `Backend/main.py:get_arbeitszeiten` verwendete `TIME_FORMAT(..., '%%H:%%i:%%s')`. MySQL Connector interpretierte darin Parameter-Platzhalter. Das verursachte `ProgrammingError: Not enough parameters for the SQL statement` und anschließend HTTP 500 im Frontend.

Die Abfrage übergibt das Format jetzt selbst als Parameter:

```sql
TIME_FORMAT(startzeit, %s) AS startzeit,
TIME_FORMAT(endzeit, %s) AS endzeit
```

Parameter: `("%H:%i:%s", "%H:%i:%s", mitarbeiter_id)`. Das behebt die Abfrage im Backend; weder Proxy noch Frontend verstecken den Fehler. Der lesende Test über `serve.py` → FastAPI → bestehendes MySQL liefert für zwei vorhandene Mitarbeitende HTTP 200 und korrekt formatierte Arbeitszeiten.

Leistungszuordnungen, Arbeitszeiten und Abwesenheiten laden unabhängig. Bei einem Ladefehler wird der betroffene Bearbeitungsbereich nicht als leer dargestellt und sein Eingabeformular nicht angeboten. Erfolgreich geladene Bereiche bleiben nutzbar. Nach Änderungen werden die Daten erneut vom Server geladen. Ungültige Zeitintervalle werden vor dem Absenden abgefangen; vorhandene serverseitige Überschneidungsprüfungen bleiben maßgeblich und liefern sichtbare Fehlermeldungen.

### Wochenkalender und Zeitzone

Startseite und Buchung zeigen Montag bis Sonntag, mit Navigation zur vorigen/nächsten Woche. Die Startseite bietet „Aktuelle Woche“. Beim Öffnen wird die aktuelle Woche angezeigt; der heutige Tag ist markiert. Vergangene Buchungstage sind deaktiviert.

Ein Frontend-Timer prüft alle 60 Sekunden auf Tageswechsel. Zusätzlich erfolgt die Prüfung bei Tab-Rückkehr, Fensterfokus und Navigation. War die aktuelle Woche ausgewählt, folgt sie dem Wochenwechsel; bewusst gewählte andere Wochen bleiben bestehen. Veraltete Buchungstage werden zurückgesetzt, Kontaktangaben bleiben erhalten. Bei Rückkehr in eine laufende Buchung werden freie Zeiten neu abgefragt; eine inzwischen entfallene Auswahl wird verworfen.

Die bestehende Geschäftszeitzone **Europe/Berlin** bestimmt „heute“, auch wenn der Browser in einer anderen Zeitzone betrieben wird. Kalendertage werden als lokale Datumswerte behandelt, nicht durch UTC-Konvertierung verschoben. Die API liefert zeitzonenlose Zeitstempel; die Oberfläche und der Kalenderexport benennen Europe/Berlin ausdrücklich. Eine konfigurierbare Zeitzone pro Unternehmen und die serverseitige Behandlung mehrdeutiger Sommer-/Winterzeit-Zeitpunkte bleiben offen.

Die API liefert nur freie Startzeiten. Daher zeigt die Buchung diese als frei an; andere Zeiten werden **nicht als gebucht erfunden**. Für eine vollständige Belegungsansicht fehlen eine autorisierte Terminliste beziehungsweise datensparsame Belegungs-/Sperrgründe mit Datumsbereich und Mitarbeiterfilter. Die Startseitenkarte zeigt eine echte Kalenderwoche, keine erfundenen Termine.

### Rückmeldungen und Aktualisierung

- Ladezustände, leere Ergebnisse und Fehler werden unterschieden.
- Veraltete Antworten können neuere Auswahlen nicht überschreiben.
- Formulare behalten bei Fehlern die Eingaben; Doppelklicks während des Buchens sind gesperrt.
- HTTP 409 bei Terminkonflikten lädt freie Zeiten erneut und verlangt eine neue Auswahl. Ein entfernter Gastkontakt wird beim nächsten Versuch neu angelegt.
- Bei Netzwerkabbruch, Timeout, HTTP 5xx oder unplausibler Buchungsantwort bleibt der Buchungsstatus ausdrücklich unklar. Keine automatische Wiederholung von `POST /termine`.
- Eine bestätigte Buchung bleibt bestätigt, wenn danach nur das Nachladen der Slots fehlschlägt.
- Leistungen und Team werden nach erfolgreichen Änderungen neu abgefragt. Gleichzeitige Nachladevorgänge können eine erforderliche Aktualisierung nicht überspringen.
- Zuordnungen werden während des Schreibens gesperrt und anschließend erneut geladen, auch nach einer Fehlermeldung.
- Löschungen/Deaktivierungen besitzen eine Bestätigung. Neue Komponenten verwenden die bestehenden Farben, Radien, größeren Schriften und responsive Layouts.

## Verwendete API-Endpunkte

Im Browser wird jeweils `/api` vorangestellt. `serve.py` entfernt dieses Präfix.

| Funktion | FastAPI-Endpunkte |
| --- | --- |
| Leistungen lesen | GET `/services`, GET `/services/{id}` |
| Leistungen verwalten | POST `/services`, PUT / DELETE `/services/{id}` |
| Mitarbeitende lesen | GET `/mitarbeiter`, GET `/mitarbeiter/{id}` |
| Mitarbeitende anlegen/bearbeiten | POST `/mitarbeiter`, PUT `/mitarbeiter/{id}` |
| Mitarbeitende deaktivieren | DELETE `/mitarbeiter/{id}` |
| Buchbare Ansprechpersonen | GET `/services/{id}/mitarbeiter` |
| Zuordnungen lesen | GET `/mitarbeiter/{id}/services` |
| Zuordnungen ändern | POST `/mitarbeiter-services`, DELETE `/mitarbeiter/{id}/services/{service_id}` |
| Arbeitszeiten | GET `/mitarbeiter/{id}/arbeitszeiten`, POST `/arbeitszeiten`, DELETE `/arbeitszeiten/{id}` |
| Abwesenheiten und datierte Pausen | GET `/mitarbeiter/{id}/abwesenheiten`, POST `/abwesenheiten`, DELETE `/abwesenheiten/{id}` |
| Freie Startzeiten | GET `/verfuegbare-termine?mitarbeiter_id=…&service_id=…&datum=YYYY-MM-DD` |
| Neuer Gastkontakt (ergänzt) | POST `/kunden` |
| Buchung | POST `/termine` |

## Grenzen und Voraussetzungen für kommerziellen Einsatz

**Nicht ungeschützt veröffentlichen:** Sämtliche Verwaltungs-Endpunkte sowie Mitarbeiter-E-Mail-Adressen, Abwesenheitsgründe und personenbezogene Kundendaten benötigen serverseitige Authentifizierung und Autorisierung. Die vorhandene Buchungs-API akzeptiert weiterhin eine frei angegebene `kunde_id`; der neue Gastablauf schließt diese direkte API-Schwachstelle nicht. Auch `/kunden` und `/termine` sind in diesem Stand nur für die private Entwicklungsumgebung gedacht. Ein Frontend-Dialog oder ein nur ausgeblendeter Menüpunkt wäre kein Schutz.

Offene Punkte:

| Bereich | Noch erforderlich |
| --- | --- |
| Zugang und Berechtigungen | Echte Anmeldung, Rollen-/Mandantentrennung und Prüfung jeder geschützten API-Aktion; überprüfte Bindung der Kundenidentität an Buchungen. |
| Kundenverifizierung | Bestätigte E-Mail-Zuordnung vor Kontenzugriff oder Zusammenführung; kein Identitätsnachweis durch bloße Texteingabe. |
| Terminverwaltung | Autorisierte Terminliste; Änderung, Statuswechsel und Stornierung. Keine entsprechenden API-Endpunkte vorhanden. |
| Vollständiger Belegungskalender | Datensparsame Belegungsinformationen, die gebuchte und anderweitig blockierte Zeiträume unterscheiden. |
| Wiederkehrende Pausen | Explizites Konzept und freigegebene Backend-Unterstützung; datierte Abwesenheiten werden nicht stillschweigend vervielfältigt. |
| Nachrichten und Versand | Keine Nachrichten-API und kein Bestätigungs-E-Mail-Versand vorhanden. |
| Sichere Wiederholungen | Serverseitige Idempotenz und Statusabfrage bei verlorenen Buchungsantworten. Der Frontend-Marker ersetzt das nicht. |
| Datenlebenszyklus | Festgelegte Aufbewahrung/Bereinigung verwaister Gastkontakte, Löschprozesse, Betreiberinformationen und Datenschutzhinweise. |
| Betrieb | Produktionshosting, TLS, sichere Konfiguration, Missbrauchsschutz, Backups/Wiederherstellung, Monitoring und festgeschriebene Abhängigkeiten. |
| Qualitätssicherung | Echte Browser-/Mobilgeräteprüfung und isolierte Datenbank-Integrationstests einschließlich konkurrierender Buchungen. |

Bekannte Beobachtungen in der **unveränderten** zentralen Buchungslogik:

- `ergebnis_service["preis"]` wird vor der Prüfung auf `None` gelesen. Eine inzwischen entfernte Dienstleistung kann dadurch einen Serverfehler verursachen.
- Die Buchung sperrt den Kundendatensatz, nicht ausdrücklich den gemeinsamen Mitarbeiter-Zeitraum. Kollisionsfreiheit bei gleichzeitig buchenden unterschiedlichen Kunden muss serverseitig geprüft und gegebenenfalls korrigiert werden. Frontend-Doppelklickschutz genügt dafür nicht.
- Ein serverseitiger Ausschluss vergangener Startzeiten ist nicht vorhanden. Das Frontend deaktiviert vergangene Tage, übernimmt aber die vom Backend gelieferten Zeiten des aktuellen Tages unverändert.

`Backend/booking_logic.py` und die SQL-Schemadateien wurden nicht geändert. Diese Punkte benötigen eine gesonderte Überarbeitung mit geklärtem Umfang.

## Geänderte Dateien

| Datei | Änderung dieser Überarbeitung |
| --- | --- |
| `Backend/main.py` | SQL-Korrektur beim Laden der Arbeitszeiten; kleiner POST-Endpunkt für neue Gastkontakte. |
| `Backend/models.py` | Validierte Gastkontakt-Eingabe und minimale ID-Antwort. |
| `frontend/app.js` | Gastbuchungsablauf, zusammenhängende Mitarbeitereinrichtung, datierte Pausen, Wochenkalender, Nachladen und sichere Fehlerzustände. |
| `frontend/api.js` | Kundenanlage sowie verständliche Meldungen zu Kontaktdaten. |
| `frontend/domain.js` | Kontaktvalidierung, Wochenberechnung und Validierung der Mitarbeitereinrichtung. |
| `frontend/serve.py` | Proxy-Freigabe für `/kunden`. |
| `frontend/styles.css` | Kalender für sieben Tage, Assistent und mobile Anpassungen innerhalb des vorhandenen Designs. |
| `frontend/tests/test_frontend.py` | Vorhandene Tests beibehalten/angepasst und um Gastbuchung, Kalender, Einrichtung, Fehler und Nachladen erweitert. |
| `frontend/README.md` | Startanleitung, Änderungen, API-Verträge, Tests und Grenzen aktualisiert. |

## Tests und Ergebnisse

Im Projektstamm mit Python 3 starten:

```sh
python3 -B frontend/tests/test_frontend.py -v
```

Die HTTP-Tests verwenden kurzlebige lokale Mock-Server. Die JavaScript-Tests führen die tatsächliche Frontend-Logik mit kontrollierten API-Antworten über die macOS-Systembibliothek JavaScriptCore aus. Auf anderen Betriebssystemen wird dieser Teil ausdrücklich übersprungen. Zwei weitere Tests prüfen die API-Verträge anhand des Backend-Quellcodes.

Abgedeckt sind unter anderem erfolgreiche/fehlgeschlagene Buchungen, leere Verfügbarkeit, ungültige Eingaben, fehlende Servicezuordnung, doppelte Submits, unklare Antworten, veraltete Anfragen, Kontaktanlage ohne Identitätsübernahme, Änderungen an Kontaktdaten, Wochen-/Jahres-/Sommerzeitgrenzen, Tab-Rückkehr, erfolgreiche und teilweise fehlgeschlagene Mitarbeitereinrichtung, ungültige/überlappende Zeitintervalle, Nachladen nach Hinzufügen/Entfernen von Arbeitszeiten und Abwesenheiten sowie gesperrte Bearbeitung bei Ladefehlern.

Zusätzlich wurden ausschließlich lesende Anfragen durch den echten lokalen Proxy und FastAPI gegen die bestehende MySQL-Datenbank geprüft: Startseite, OpenAPI, Leistungen, Team, Leistungszuordnungen, Arbeitszeiten und Abwesenheiten für zwei Mitarbeitende sowie servicebezogene Mitarbeitende lieferten HTTP 200. Der frühere Arbeitszeitenfehler ist dabei nicht mehr aufgetreten.

Es wurden keine echten Testbuchungen, Verwaltungsänderungen oder destruktiven Datenbankoperationen ausgeführt. HTML-Tagstruktur der Hauptansichten und aller Assistentenschritte sowie CSS-Syntax wurden geprüft. Eine visuelle Prüfung und Interaktion in einem echten Browser war in dieser Umgebung nicht verfügbar; JavaScriptCore und HTML-Prüfungen ersetzen diese Prüfung nicht.


### Frontend-Aktualisierung vom 13. November 2026

- Die Mitarbeitereinrichtung übernimmt Arbeitszeiten standardmäßig auf Montag bis Sonntag. Die beiden Wochenzeitfelder ändern alle Tage; der Stift gibt die Zeitfelder eines einzelnen Tages frei. Nicht benötigte Arbeitstage können abgewählt werden.
- Auch beim Ergänzen von Arbeitszeiten ist „Für alle Wochentage übernehmen“ vorausgewählt. Überschneidungen werden vorab geprüft. Bei einem teilweise fehlgeschlagenen Wochenvorgang werden die bestätigten Tage angezeigt und erneutes Absenden gesperrt.
- Der Stift neben gespeicherten Zeiten bearbeitet genau einen Zeitblock. Da es keinen Update-Endpunkt gibt, führt das Frontend DELETE und POST aus. Das ist nicht atomar: Scheitert POST nach erfolgreichem DELETE, ist die bisherige Zeit entfernt. Der Dialog meldet diesen Zustand und fordert zum Nachladen auf; er wiederholt keine Schreibvorgänge automatisch.
- Unter „Zeiten & Leistungen“ lassen sich mehrere gemeinsame Pausen mit „+ Pause hinzufügen“ erfassen. Sie werden als datierte Abwesenheiten für alle beim Öffnen geladenen Mitarbeitenden gespeichert. Keine automatische Wiederholung und keine automatische Übernahme für später angelegte Personen. Einzelne Abwesenheiten und das Entfernen von Pausen bleiben pro Person möglich. Bei Teilerfolgen wird die Zahl bestätigter Einträge angegeben.
- Kalender und Hinweis-Karten stehen in getrennten Layoutzeilen. Die Wochenanzeige unterscheidet „Deine Woche“, „Folgewoche“ und „Vorherige Wochen“.
- Der lokale Verwaltungszugang fragt einen Nutzernamen für die persönliche Begrüßung ab. Die Animation dauert 800 ms, bei reduzierter Bewegung entfällt sie. Der Name wird nur im Arbeitsspeicher gehalten. Dies ergänzt keine Authentifizierung.

Das Backend und der bestehende Proxy `serve.py` bleiben unverändert. Die zusätzlichen Abläufe verwenden ausschließlich vorhandene Endpunkte. Die Frontend-Suite enthält Verhaltenstests für Wochenübernahme, Tagesersatz, Fehler nach dem Entfernen, gemeinsame Pausen, überschneidende Pausen und die persönliche Begrüßung.

### Korrektur: tägliche Pausen ohne Datum (13. November 2026)

Diese Änderung ersetzt die oben beschriebene datierte Sammelpausen-Funktion:

- „Tägliche Pausen bearbeiten“ verwendet ausschließlich Uhrzeiten, etwa 12:00–12:30. Mehrere Zeilen sind über „+ Pause hinzufügen“ möglich; sie lassen sich bearbeiten oder entfernen. Eine leere gespeicherte Liste hebt die gemeinsamen Pausen auf.
- Die Regeln gelten an jedem Tag für alle Mitarbeitenden einschließlich später angelegter Personen. Individuelle Abwesenheiten behalten Datum und Von-/Bis-Uhrzeit.
- `serve.py` speichert die Regeln atomar in `frontend/.daily-breaks.json`. Diese Datei ist nicht öffentlich abrufbar und sollte bei einem Umzug des lokalen Frontend-Servers mitgenommen werden. Fehlende Datei bedeutet anfangs keine Pausen; eine beschädigte Datei führt zu einer sichtbaren Fehlermeldung und sperrt die Terminprüfung, statt Pausen zu ignorieren.
- Der lokale Endpunkt `/frontend-api/daily-breaks` unterstützt GET und PUT. Eine Revision verhindert das unbemerkte Überschreiben zwischen zwei geöffneten Dialogen.
- Der Frontend-Proxy filtert die vom Backend gelieferten Startzeiten anhand der gesamten Leistungsdauer und prüft tägliche Pausen nochmals vor POST `/api/termine`. Termine dürfen genau zum Pausenbeginn enden oder genau am Pausenende anfangen. Zeitangaben entsprechen dem bestehenden Europe/Berlin-Vertrag.
- Backend-Dateien und Datenbankschema bleiben unverändert. **Direkte Aufrufe des Backends auf Port 8000 umgehen diese Frontend-Server-Regeln.** Für einen späteren Betrieb mit weiteren API-Clients muss die Pausenprüfung ins Backend übernommen werden.
- Bestehende Termine und zuvor angelegte datierte Abwesenheiten werden nicht automatisch geändert oder gelöscht.

Im v1.0-Referenzlauf bestanden alle 62 Frontend-Tests. Die Aufschlüsselung nach Testklasse steht im [Testbericht](../docs/testing.md).
