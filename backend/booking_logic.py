
from datetime import datetime, timedelta, time, date
if __package__:
    from .database import datenbank_verbinden
    from .daily_breaks import with_break_rules, overlaps_break
else:
    from database import datenbank_verbinden
    from daily_breaks import with_break_rules, overlaps_break



#Umwandlung MySQL zeitdauer in time objekt

def timedelta_zu_time(wert: timedelta) -> time:
    sekunden = int(wert.total_seconds())

    stunden, rest = divmod(sekunden, 3600)
    minuten, sekunden = divmod(rest, 60)

    if not 0 <= stunden < 24:
        raise ValueError("Arbeitszeit liegt außerhalb eines Tages")

    return time(stunden, minuten, sekunden)



def berechne_terminende(
        start: datetime,
        dauer_minuten: int

) -> datetime:

    if dauer_minuten <= 0:
        raise ValueError(
            "Die Dauer muss postiv sein"
        )

    return start + timedelta(
        minutes=dauer_minuten
    )


def liegt_in_arbeitszeit(
    termin_start: time,
    termin_ende: time,
    arbeit_start: time,
    arbeit_ende: time
) -> bool:

    return (
        termin_start >= arbeit_start
        and termin_ende <= arbeit_ende
    )


def überschneiden_sich(
        start_a: datetime,
        ende_a: datetime,
        start_b: datetime,
        ende_b: datetime
    ) -> bool:

    return (
        start_a < ende_b
        and ende_a > start_b
    )


def generiere_startzeiten(
    datum: datetime,
    arbeit_start: time,
    arbeit_ende: time,
    dauer_minuten: int,
    raster_minuten: int = 15
) -> list[datetime]:

    if dauer_minuten <= 0 or raster_minuten <= 0:
        raise ValueError("Dauer und Raster müssen positiv sein.")

    start = datetime.combine(datum.date(), arbeit_start)
    ende_arbeitszeit = datetime.combine(datum.date(), arbeit_ende)

    freie_startzeiten = []

    #Verwende timedelta(minutes=dauer_minuten) weil python kein datetime objekt mit einem int addieren kann
    # mit timedelta wandel ich die minuten in eine zeitdauer um, die python zu einem datetime addieren kann

    while start + timedelta(minutes=dauer_minuten) <= ende_arbeitszeit:
        freie_startzeiten.append(start)
        start += timedelta(minutes=raster_minuten)

    return freie_startzeiten


def filtere_belegte_startzeiten(
    startzeiten: list[datetime],
    dauer_minuten: int,
    bestehende_termine: list[tuple[datetime, datetime]]
) -> list[datetime]:

    verfuegbare_startzeiten = []

    for start in startzeiten:
        ende = berechne_terminende(start, dauer_minuten)

        ist_belegt = False

        for bestehender_start, bestehendes_ende in bestehende_termine:

            if überschneiden_sich(
                start,
                ende,
                bestehender_start,
                bestehendes_ende
            ):
                ist_belegt = True
                print("Überschneidung gefunden", start)
                break

        if not ist_belegt:
            verfuegbare_startzeiten.append(start)

    return verfuegbare_startzeiten


def lade_bestehende_termine(
    mitarbeiter_id: int,
    datum: date,
    cursor=None
) -> list[tuple[datetime, datetime]]:

    tagesbeginn = datetime.combine(datum, time.min)
    tagesende = tagesbeginn + timedelta(days=1)

    # Wenn kein Cursor übergeben wurde, selbst erstellen
    eigene_verbindung = cursor is None

    if eigene_verbindung:
        verbindung = datenbank_verbinden()
        cursor = verbindung.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT start_at, ende_at
            FROM termine
            WHERE mitarbeiter_id = %s
              AND ende_at > %s
              AND start_at < %s
              AND status IN ('gebucht', 'bestaetigt')
            ORDER BY start_at
        """, (
            mitarbeiter_id,
            tagesbeginn,
            tagesende
        ))

        ergebnisse = cursor.fetchall()

        return [
            (termin["start_at"], termin["ende_at"])
            for termin in ergebnisse
        ]

    finally:
        if eigene_verbindung:
            cursor.close()
            verbindung.close()


def lade_arbeitszeiten(
    mitarbeiter_id: int,
    wochentag: int,
    cursor=None
) -> list[tuple[time, time]]:

    # Wenn kein Cursor übergeben wurde, selbst erstellen
    eigene_verbindung = cursor is None

    if eigene_verbindung:
        verbindung = datenbank_verbinden()
        cursor = verbindung.cursor(dictionary=True)

    try:
        # 1. SQL-Abfrage ausführen

        cursor.execute("""
            select startzeit, endzeit
            from arbeitszeiten
            where mitarbeiter_id = %s
            and wochentag = %s
            order by startzeit
        """, (mitarbeiter_id, wochentag))

        # 2. Ergebnisse abrufen

        ergebnisse = cursor.fetchall()

        # 3. Arbeitszeiten in time-Objekte umwandeln

        arbeitszeiten = []

        for eintrag in ergebnisse:
            start = timedelta_zu_time(eintrag["startzeit"])
            ende = timedelta_zu_time(eintrag["endzeit"])

            arbeitszeiten.append((start, ende)) #Liste ein Tupel hinzufügen

        # 4. Liste mit Arbeitszeit-Tupeln zurückgeben

        return arbeitszeiten

    finally:
        if eigene_verbindung:
            cursor.close()
            verbindung.close()


def lade_abwesenheiten(
        mitarbeiter_id: int,
        datum: date,
        cursor=None
) -> list[tuple[datetime, datetime]]:

    tagesbeginn = datetime.combine(datum, time.min)
    tagesende = tagesbeginn + timedelta(days=1)

    # Wenn kein Cursor übergeben wurde, selbst erstellen
    eigene_verbindung = cursor is None

    if eigene_verbindung:
        verbindung = datenbank_verbinden()
        cursor = verbindung.cursor(dictionary=True)

    try:
        cursor.execute("""
            select start_at, ende_at
            from abwesenheiten
            where mitarbeiter_id = %s
            and start_at < %s
            and ende_at > %s
            order by start_at
        """, (mitarbeiter_id, tagesende, tagesbeginn))

        ergebnisse = cursor.fetchall()

        return [
            (eintrag["start_at"], eintrag["ende_at"])
            for eintrag in ergebnisse
        ]

    finally:
        if eigene_verbindung:
            cursor.close()
            verbindung.close()


@with_break_rules
def berechne_verfuegbare_startzeiten(
    mitarbeiter_id: int,
    datum: date,
    dauer_minuten: int,
    *, daily_breaks
) -> list[datetime]:

    wochentag = datum.isoweekday()

    arbeitszeiten = lade_arbeitszeiten(
        mitarbeiter_id,
        wochentag
    )

    startzeiten = []

    for arbeit_start, arbeit_ende in arbeitszeiten:

        zeiten = generiere_startzeiten(
            datetime.combine(datum, time.min),
            arbeit_start,
            arbeit_ende,
            dauer_minuten
        )

        startzeiten.extend(zeiten)

    bestehende_termine = lade_bestehende_termine(
        mitarbeiter_id,
        datum
    )

    abwesenheiten = lade_abwesenheiten(
        mitarbeiter_id,
        datum
    )

    blockierte_zeiten = bestehende_termine + abwesenheiten

    freie_startzeiten = filtere_belegte_startzeiten(
        startzeiten,
        dauer_minuten,
        blockierte_zeiten
    )

    return [start for start in freie_startzeiten
            if not overlaps_break(start.isoformat(), dauer_minuten, daily_breaks)]


def lade_mitarbeiter_fuer_service(service_id: int):

    verbindung = datenbank_verbinden()

    try:
        cursor = verbindung.cursor(dictionary=True)

        try:
            cursor.execute("""
                select m.id, m.name
                from mitarbeiter as m
                join mitarbeiter_services as ms
                on m.id = ms.mitarbeiter_id

                where ms.service_id = %s
                and m.aktiv = True;
            """, (service_id,))

            return cursor.fetchall()

        finally:
            cursor.close()

    finally:
        verbindung.close()


@with_break_rules
def buche_termin(
    kunde_id: int,
    mitarbeiter_id: int,
    service_id: int,
    start_at: datetime,
    *, daily_breaks
):
    if start_at.tzinfo is not None:
        raise ValueError("Bitte lokale Terminzeiten ohne Zeitzonenoffset verwenden (Europe/Berlin).")

    verbindung = datenbank_verbinden()

    try:
        cursor = verbindung.cursor(dictionary=True)

        try:
            verbindung.start_transaction(
                isolation_level="Read Committed"
            )            

            # 1. Kunde prüfen


            cursor.execute("""
            select id from kunden
            where id = %s
            for update
            """, (kunde_id,))


            ergebnis_kunde = cursor.fetchone()

            if ergebnis_kunde is None:
                raise ValueError("Kunde existiert nicht")

            # 2. Service prüfen und Dauer laden

            cursor.execute("""
                select name, id, dauer_minuten, preis
                from services
                where id = %s;
            """, (service_id,))

            ergebnis_service = cursor.fetchone()

            if ergebnis_service is None:
                raise ValueError("Service existiert nicht")

            preis_snapshot = ergebnis_service["preis"]

            # 3. Mitarbeiter und Servicezuordnung prüfen

            cursor.execute("""
                select m.id, m.name, m.aktiv
                from mitarbeiter as m
                join mitarbeiter_services as ms
                on m.id = ms.mitarbeiter_id

                where m.id = %s
                and ms.service_id = %s
                and m.aktiv = True;
            """, (mitarbeiter_id, service_id))

            ergebnis_mitarbeiter = cursor.fetchone()

            if ergebnis_mitarbeiter is None:
                raise ValueError("Mitarbeiter ist Service nicht zugeordnet")

            # 4. Endzeit berechnen

            dauer = ergebnis_service["dauer_minuten"]

            ende_at = berechne_terminende(start_at, dauer)

            if overlaps_break(start_at.isoformat(), dauer, daily_breaks):
                raise ValueError("Der Termin überschneidet sich mit einer täglichen Pause.")

            # 5. Arbeitszeiten und Abwesenheiten prüfen

            if start_at.date() != ende_at.date():
                raise ValueError("Termin darf nicht über Mitternacht gehen")

            if ende_at <= start_at:
                raise ValueError("Ungültige Termindauer")

            wochentag = start_at.isoweekday()

            # Gemeinsamen Cursor übergeben
            arbeitszeiten = lade_arbeitszeiten(
                mitarbeiter_id,
                wochentag,
                cursor=cursor
            )

            termin_passt = False

            for arbeit_start, arbeit_ende in arbeitszeiten:

                if liegt_in_arbeitszeit(
                    start_at.time(),
                    ende_at.time(),
                    arbeit_start,
                    arbeit_ende
                ):
                    termin_passt = True
                    break

            if not termin_passt:
                raise ValueError("Termin liegt außerhalb der Arbeitszeit")

            datum = start_at.date()

            # Gemeinsamen Cursor übergeben
            abwesenheiten = lade_abwesenheiten(
                mitarbeiter_id,
                datum,
                cursor=cursor
            )

            for abwesenheiten_start, abwesenheiten_ende in abwesenheiten:

                if überschneiden_sich(
                    start_at,
                    ende_at,
                    abwesenheiten_start,
                    abwesenheiten_ende
                ):
                    raise ValueError("Termin überschneidet sich mit Abwesenheit")

            # 6. Terminüberschneidungen prüfen

            datum = start_at.date()

            # Gemeinsamen Cursor übergeben
            vorherige_termine = lade_bestehende_termine(
                mitarbeiter_id,
                datum,
                cursor=cursor
            )

            for termin_start, termin_ende in vorherige_termine:
                if überschneiden_sich(
                    start_at,
                    ende_at,
                    termin_start,
                    termin_ende
                ):
                    raise ValueError("Termin überschneidet sich!")

            # 7. Termin transaktionssicher speichern

            cursor.execute("""
                insert into termine(
                kunde_id, mitarbeiter_id,
                service_id, start_at,
                ende_at, status,
                preis_snapshot)
                Values(%s,%s,%s,%s,%s,%s, %s)
            """, (
                kunde_id,
                mitarbeiter_id,
                service_id,
                start_at,
                ende_at,
                "gebucht",
                preis_snapshot
            ))

            termin_id = cursor.lastrowid

            verbindung.commit()

            # 8. Buchungsbestätigung zurückgeben

            return {
                "termin_id": termin_id,
                "kunde_id": kunde_id,
                "mitarbeiter_id": mitarbeiter_id,
                "service_id": service_id,
                "start_at": start_at,
                "ende_at": ende_at,
                "status": "gebucht"
            }

        except Exception:
            verbindung.rollback()
            raise

        finally:
            cursor.close()

    finally:
        verbindung.close()

    
    


if __name__ == "__main__":

    startzeiten = berechne_verfuegbare_startzeiten(
        mitarbeiter_id=1,
        datum=date(2026, 11, 3),
        dauer_minuten=30
    )

    for start in startzeiten:
        print(start.strftime("%H:%M"))
