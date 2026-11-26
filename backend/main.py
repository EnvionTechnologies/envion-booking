from fastapi import FastAPI, HTTPException, status
from datetime import date, datetime
from pydantic import BaseModel, Field
from daily_breaks import read_breaks, save_breaks
from booking_logic import (
    berechne_verfuegbare_startzeiten, 
    lade_mitarbeiter_fuer_service,
    buche_termin)
from database import datenbank_verbinden
from models import ServiceCreate, ServiceUpdate, ServiceOut, KundeCreate, KundeCreated
import mysql.connector
import logging
from contextlib import contextmanager
from models import (
    MitarbeiterCreate,
    MitarbeiterUpdate,
    MitarbeiterOut,
    MitarbeiterServiceCreate,
    ArbeitszeitCreate,
    ArbeitszeitOut,
    AbwesenheitCreate,
    AbwesenheitOut
)

logger = logging.getLogger(__name__)

app = FastAPI()


class TerminErstellen(BaseModel):
    kunde_id: int = Field(gt=0)
    mitarbeiter_id: int = Field(gt=0)
    service_id: int = Field(gt=0)
    start_at: datetime

@contextmanager
def service_db():
    verbindung = None
    cursor = None

    try:
        verbindung = datenbank_verbinden()
        cursor = verbindung.cursor(dictionary=True)

        yield verbindung, cursor

    except mysql.connector.IntegrityError:
        if verbindung is not None:
            try:
                verbindung.rollback()
            except mysql.connector.Error:
                logger.exception("Rollback fehlgeschlagen")

        logger.exception("Datenbank-Constraint verletzt")

        raise HTTPException(
            status_code=409,
            detail="Datenbankkonflikt"
        )

    except mysql.connector.Error:
        if verbindung is not None:
            try:
                verbindung.rollback()
            except mysql.connector.Error:
                logger.exception("Rollback fehlgeschlagen")

        logger.exception("Datenbankoperation fehlgeschlagen")

        raise HTTPException(
            status_code=500,
            detail="Interner Datenbankfehler"
        )

    finally:
        if cursor is not None:
            try:
                cursor.close()
            except mysql.connector.Error:
                logger.exception("Cursor konnte nicht geschlossen werden")

        if verbindung is not None:
            try:
                verbindung.close()
            except mysql.connector.Error:
                logger.exception("Verbindung konnte nicht geschlossen werden")


# -----------------------------------
# POST - DIENSTLEISTUNG ERSTELLEN
# -----------------------------------

@app.post(
    "/services",
    response_model=ServiceOut,
    status_code=status.HTTP_201_CREATED
)
def create_service(service: ServiceCreate):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            INSERT INTO services
                (name, preis, dauer_minuten)
            VALUES (%s, %s, %s)
        """, (
            service.name,
            service.preis,
            service.dauer_minuten
        ))

        service_id = cursor.lastrowid

        verbindung.commit()

        cursor.execute("""
            SELECT id, name, preis, dauer_minuten
            FROM services
            WHERE id = %s
        """, (service_id,))

        return cursor.fetchone()


# -----------------------------------
# GET - ALLE DIENSTLEISTUNGEN
# -----------------------------------

@app.get(
    "/services",
    response_model=list[ServiceOut]
)
def get_services():

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id, name, preis, dauer_minuten
            FROM services
            ORDER BY id ASC
        """)

        

        return cursor.fetchall()


# -----------------------------------
# GET - EINZELNE DIENSTLEISTUNG
# -----------------------------------

@app.get(
    "/services/{service_id}",
    response_model=ServiceOut
)
def get_service(service_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id, name, preis, dauer_minuten
            FROM services
            WHERE id = %s
        """, (service_id,))

        service = cursor.fetchone()

        if service is None:
            raise HTTPException(
                status_code=404,
                detail="Dienstleistung nicht gefunden"
            )

        return service


# -----------------------------------
# PUT - DIENSTLEISTUNG AKTUALISIEREN
# -----------------------------------

@app.put(
    "/services/{service_id}",
    response_model=ServiceOut
)
def update_service(
    service_id: int,
    service: ServiceUpdate
):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id
            FROM services
            WHERE id = %s
        """, (service_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Dienstleistung nicht gefunden"
            )

        cursor.execute("""
            UPDATE services
            SET name = %s,
                preis = %s,
                dauer_minuten = %s
            WHERE id = %s
        """, (
            service.name,
            service.preis,
            service.dauer_minuten,
            service_id
        ))

        verbindung.commit()

        cursor.execute("""
            SELECT id, name, preis, dauer_minuten
            FROM services
            WHERE id = %s
        """, (service_id,))

        return cursor.fetchone()


# -----------------------------------
# DELETE - DIENSTLEISTUNG LÖSCHEN
# -----------------------------------

@app.delete(
    "/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_service(service_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            DELETE FROM services
            WHERE id = %s
        """, (service_id,))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Dienstleistung nicht gefunden"
            )

        verbindung.commit()

    return None


# ======================================
# MITARBEITER
# ======================================

@app.post(
    "/mitarbeiter",
    response_model=MitarbeiterOut,
    status_code=201
)
def create_mitarbeiter(data: MitarbeiterCreate):

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            INSERT INTO mitarbeiter (name, email)
            VALUES (%s, %s)
        """, (data.name.strip(), data.email))

        mitarbeiter_id = cursor.lastrowid
        verbindung.commit()

        cursor.execute("""
            SELECT id, name, email, aktiv
            FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        return cursor.fetchone()


@app.get(
    "/mitarbeiter",
    response_model=list[MitarbeiterOut]
)
def get_mitarbeiter():

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            SELECT id, name, email, aktiv
            FROM mitarbeiter
            ORDER BY id
        """)

        return cursor.fetchall()


@app.get(
    "/mitarbeiter/{mitarbeiter_id}",
    response_model=MitarbeiterOut
)
def get_mitarbeiter_by_id(mitarbeiter_id: int):

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            SELECT id, name, email, aktiv
            FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        mitarbeiter = cursor.fetchone()

        if mitarbeiter is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        return mitarbeiter


@app.put(
    "/mitarbeiter/{mitarbeiter_id}",
    response_model=MitarbeiterOut
)
def update_mitarbeiter(
    mitarbeiter_id: int,
    data: MitarbeiterUpdate
):

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            UPDATE mitarbeiter
            SET name = %s,
                email = %s,
                aktiv = %s
            WHERE id = %s
        """, (
            data.name.strip(),
            data.email,
            data.aktiv,
            mitarbeiter_id
        ))

        cursor.execute("""
            SELECT id, name, email, aktiv
            FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        mitarbeiter = cursor.fetchone()

        if mitarbeiter is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        verbindung.commit()
        return mitarbeiter


@app.delete(
    "/mitarbeiter/{mitarbeiter_id}",
    status_code=204
)
def deactivate_mitarbeiter(mitarbeiter_id: int):

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            UPDATE mitarbeiter
            SET aktiv = FALSE
            WHERE id = %s
        """, (mitarbeiter_id,))

        if cursor.rowcount == 0:
            cursor.execute("""
                SELECT id
                FROM mitarbeiter
                WHERE id = %s
            """, (mitarbeiter_id,))

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Mitarbeiter nicht gefunden"
                )

        verbindung.commit()
        return None



# ======================================
# MITARBEITER - SERVICES
# ======================================

@app.post(
    "/mitarbeiter-services",
    status_code=201
)
def assign_service(data: MitarbeiterServiceCreate):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT aktiv
            FROM mitarbeiter
            WHERE id = %s
        """, (data.mitarbeiter_id,))

        mitarbeiter = cursor.fetchone()

        if mitarbeiter is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        if not mitarbeiter["aktiv"]:
            raise HTTPException(
                status_code=409,
                detail="Mitarbeiter ist deaktiviert"
            )

        cursor.execute("""
            SELECT id FROM services
            WHERE id = %s
        """, (data.service_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Service nicht gefunden"
            )

        cursor.execute("""
            SELECT 1
            FROM mitarbeiter_services
            WHERE mitarbeiter_id = %s
              AND service_id = %s
        """, (
            data.mitarbeiter_id,
            data.service_id
        ))

        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="Zuordnung existiert bereits"
            )

        cursor.execute("""
            INSERT INTO mitarbeiter_services
                (mitarbeiter_id, service_id)
            VALUES (%s, %s)
        """, (
            data.mitarbeiter_id,
            data.service_id
        ))

        verbindung.commit()

        return {
            "mitarbeiter_id": data.mitarbeiter_id,
            "service_id": data.service_id
        }


@app.get("/mitarbeiter/{mitarbeiter_id}/services")
def get_mitarbeiter_services(mitarbeiter_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        cursor.execute("""
            SELECT s.id, s.name, s.preis,
                   s.dauer_minuten
            FROM services s
            INNER JOIN mitarbeiter_services ms
                ON s.id = ms.service_id
            WHERE ms.mitarbeiter_id = %s
            ORDER BY s.name
        """, (mitarbeiter_id,))

        return cursor.fetchall()


@app.delete(
    "/mitarbeiter/{mitarbeiter_id}/services/{service_id}",
    status_code=204
)
def remove_mitarbeiter_service(
    mitarbeiter_id: int,
    service_id: int
):

    with service_db() as (verbindung, cursor):
        cursor.execute("""
            DELETE FROM mitarbeiter_services
            WHERE mitarbeiter_id = %s
              AND service_id = %s
        """, (mitarbeiter_id, service_id))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Zuordnung nicht gefunden"
            )

        verbindung.commit()
        return None



# ======================================
# ARBEITSZEITEN
# ======================================

@app.post(
    "/arbeitszeiten",
    response_model=ArbeitszeitOut,
    status_code=201
)
def create_arbeitszeit(data: ArbeitszeitCreate):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id, aktiv
            FROM mitarbeiter
            WHERE id = %s
        """, (data.mitarbeiter_id,))

        mitarbeiter = cursor.fetchone()

        if mitarbeiter is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        if not mitarbeiter["aktiv"]:
            raise HTTPException(
                status_code=409,
                detail="Mitarbeiter ist deaktiviert"
            )

        cursor.execute("""
            SELECT id
            FROM arbeitszeiten
            WHERE mitarbeiter_id = %s
              AND wochentag = %s
              AND startzeit < %s
              AND endzeit > %s
        """, (
            data.mitarbeiter_id,
            data.wochentag,
            data.endzeit.strftime("%H:%M:%S"),
            data.startzeit.strftime("%H:%M:%S")
        ))

        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="Arbeitszeit überschneidet sich"
            )

        cursor.execute("""
            INSERT INTO arbeitszeiten
                (mitarbeiter_id, wochentag,
                 startzeit, endzeit)
            VALUES (%s, %s, %s, %s)
        """, (
            data.mitarbeiter_id,
            data.wochentag,
            data.startzeit.strftime("%H:%M:%S"),
            data.endzeit.strftime("%H:%M:%S")
        ))
        
        arbeitszeit_id = cursor.lastrowid
        verbindung.commit()
        
        return {
            "id": arbeitszeit_id,
            "mitarbeiter_id": data.mitarbeiter_id,
            "wochentag": data.wochentag,
            "startzeit": data.startzeit,
            "endzeit": data.endzeit
            
        }




@app.get(
    "/mitarbeiter/{mitarbeiter_id}/arbeitszeiten",
    response_model=list[ArbeitszeitOut]
)
def get_arbeitszeiten(mitarbeiter_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        cursor.execute("""
            SELECT id, mitarbeiter_id, wochentag,
                TIME_FORMAT(startzeit, %s) AS startzeit,
                TIME_FORMAT(endzeit, %s) AS endzeit
            FROM arbeitszeiten
            WHERE mitarbeiter_id = %s
            ORDER BY wochentag, startzeit
        """, ("%H:%i:%s", "%H:%i:%s", mitarbeiter_id))

        return cursor.fetchall()



@app.delete(
    "/arbeitszeiten/{arbeitszeit_id}",
    status_code=204
)
def delete_arbeitszeit(arbeitszeit_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            DELETE FROM arbeitszeiten
            WHERE id = %s
        """, (arbeitszeit_id,))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Arbeitszeit nicht gefunden"
            )

        verbindung.commit()
        return None



# ======================================
# ABWESENHEITEN
# ======================================

@app.post(
    "/abwesenheiten",
    response_model=AbwesenheitOut,
    status_code=201
)
def create_abwesenheit(data: AbwesenheitCreate):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id FROM mitarbeiter
            WHERE id = %s
        """, (data.mitarbeiter_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        cursor.execute("""
            SELECT id
            FROM abwesenheiten
            WHERE mitarbeiter_id = %s
              AND start_at < %s
              AND ende_at > %s
        """, (
            data.mitarbeiter_id,
            data.ende_at,
            data.start_at
        ))

        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="Abwesenheit überschneidet sich"
            )

        cursor.execute("""
            INSERT INTO abwesenheiten
                (mitarbeiter_id, start_at,
                 ende_at, grund)
            VALUES (%s, %s, %s, %s)
        """, (
            data.mitarbeiter_id,
            data.start_at,
            data.ende_at,
            data.grund
        ))

        abwesenheit_id = cursor.lastrowid
        verbindung.commit()

        cursor.execute("""
            SELECT id, mitarbeiter_id,
                   start_at, ende_at, grund
            FROM abwesenheiten
            WHERE id = %s
        """, (abwesenheit_id,))

        return cursor.fetchone()


@app.get(
    "/mitarbeiter/{mitarbeiter_id}/abwesenheiten",
    response_model=list[AbwesenheitOut]
)
def get_abwesenheiten(mitarbeiter_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            SELECT id FROM mitarbeiter
            WHERE id = %s
        """, (mitarbeiter_id,))

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Mitarbeiter nicht gefunden"
            )

        cursor.execute("""
            SELECT id, mitarbeiter_id,
                   start_at, ende_at, grund
            FROM abwesenheiten
            WHERE mitarbeiter_id = %s
            ORDER BY start_at
        """, (mitarbeiter_id,))

        return cursor.fetchall()


@app.delete(
    "/abwesenheiten/{abwesenheit_id}",
    status_code=204
)
def delete_abwesenheit(abwesenheit_id: int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
            DELETE FROM abwesenheiten
            WHERE id = %s
        """, (abwesenheit_id, ))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Abwesenheit nicht gefunden"
            )

        verbindung.commit()
        return None


@app.get("/verfuegbare-termine")
def get_verfuegbare_termine(
    mitarbeiter_id: int,
    service_id: int,
    datum: date
):
    with service_db() as (verbindung, cursor):

        cursor.execute("""
        select id, dauer_minuten
        from services
        where id = %s
        """, (service_id,))

        service = cursor.fetchone()

        if service is None:
            raise HTTPException(
                status_code=404,
                detail="not found"
            )

        dauer_minuten = service["dauer_minuten"]

        # Mitarbeiter und Servicezuordnung abprüfen

        cursor.execute("""select m.id, m.name, m.aktiv 
        from mitarbeiter as m
        join mitarbeiter_services as ms
        on m.id = ms.mitarbeiter_id
        where m.id = %s
        and ms.service_id = %s
        and m.aktiv = True;
        """, (mitarbeiter_id, service_id))


        mitarbeiter = cursor.fetchone()

        if mitarbeiter is None:
            raise HTTPException(
                status_code=404,
                detail="Nicht zugeordnet"
            )


        # Verfügbare Startzeiten berechnen

    freie_startzeiten = berechne_verfuegbare_startzeiten(
        mitarbeiter_id,
        datum,
        dauer_minuten
    )

    return {
        "mitarbeiter_id": mitarbeiter_id,
        "service_id": service_id,
        "datum": datum,
        "dauer_minuten": dauer_minuten,
        "verfuegbare_startzeiten": freie_startzeiten
    }

    
# Buchungsprozesse 

@app.post("/termine", status_code=201)
def erstelle_termin(termin: TerminErstellen):
    try:
        ergebnis = buche_termin(
            kunde_id = termin.kunde_id,
            mitarbeiter_id=termin.mitarbeiter_id,
            service_id=termin.service_id,
            start_at=termin.start_at
        )

        return ergebnis
    except ValueError as fehler:
        raise HTTPException(
            status_code=409,
            detail=str(fehler)
        )

    except mysql.connector.Error:
        logger.exception("Fehler beim Buchen des Termins")
        raise HTTPException(
            status_code=500,
            detail="interner Datenbankfehler"
        )

@app.get("/services/{service_id}/mitarbeiter")
def get_mitarbeiter_fuer_service(service_id: int):
    return lade_mitarbeiter_fuer_service(service_id)


        

@app.post("/kunden", response_model=KundeCreated, status_code=201)
def create_customer(data: KundeCreate):
    """Neuer Gastkontakt. Niemals bestehende Identität anhand der E-Mail übernehmen.

    Nur für die lokale Entwicklung. Kein Login, keine Verifizierung und keine
    Berechtigung zum Zugriff auf bestehende Kundendaten. Keine Kunden-Such-API.
    """
    with service_db() as (verbindung, cursor):
        cursor.execute(
            "INSERT INTO kunden (name, email) VALUES (%s, %s)",
            (data.name, str(data.email)),
        )
        customer_id = cursor.lastrowid
        verbindung.commit()
        return {"id": customer_id}


class DailyBreaksUpdate(BaseModel):
    breaks: list[dict[str, str]] = Field(max_length=50)
    revision: int = Field(ge=0, strict=True)


@app.get('/daily-breaks')
def get_daily_breaks():
    return read_breaks()


@app.put('/daily-breaks')
def put_daily_breaks(data: DailyBreaksUpdate):
    return save_breaks(data.breaks, data.revision)


@app.get('/termine')
def get_termine():
    """Local administration: all stored appointments, including historical ones."""
    with service_db() as (_, cursor):
        cursor.execute("""
            SELECT t.id, t.kunde_id, t.mitarbeiter_id, t.service_id,
                   t.start_at, t.ende_at, t.status, t.preis_snapshot,
                   k.name AS kunde_name, m.name AS mitarbeiter_name,
                   s.name AS service_name
            FROM termine t
            LEFT JOIN kunden k ON k.id = t.kunde_id
            LEFT JOIN mitarbeiter m ON m.id = t.mitarbeiter_id
            LEFT JOIN services s ON s.id = t.service_id
            ORDER BY t.start_at DESC, t.id DESC
        """, ())
        return cursor.fetchall()


@app.delete("/termine/{termin_id}", status_code=204)
def termin_loeschen(termin_id : int):

    with service_db() as (verbindung, cursor):

        cursor.execute("""
        delete from termine
        where id = %s
        """ , (termin_id, ))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Termin nicht gefunden"
            )
        
        verbindung.commit()
        
        return None


