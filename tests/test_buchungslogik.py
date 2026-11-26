import pytest
from datetime import datetime, time, timedelta, date
from backend.booking_logic import (
    überschneiden_sich, 
    liegt_in_arbeitszeit,
    berechne_terminende,
    generiere_startzeiten,
    filtere_belegte_startzeiten,
    timedelta_zu_time,
    lade_bestehende_termine)

from unittest.mock import MagicMock, patch


def test_terminueberschneidung():

    start_a = datetime(2026, 11, 11, 9, 0)
    ende_a = datetime(2026, 11, 11, 9, 30)


    start_b = datetime(2026, 11, 11, 9, 15)
    ende_b = datetime(2026, 11, 11, 9, 45)

    assert überschneiden_sich(
        start_a, ende_a, start_b, ende_b
    ) is True


def test_keine_terminueberschneidung():

    start_a = datetime(2026, 11, 11, 9, 0)
    ende_a = datetime(2026, 11, 11, 9, 30)


    start_b = datetime(2026, 11, 11, 9, 30)
    ende_b = datetime(2026, 11, 11, 10, 00)

    assert überschneiden_sich(
        start_a, ende_a, start_b, ende_b
    ) is False




@pytest.mark.parametrize(
    "start_a, ende_a, start_b, ende_b, erwartet",
    [
        (
            datetime(2026, 11, 11, 9, 0),
            datetime(2026, 11, 11, 9, 30),
            datetime(2026, 11, 11, 9, 15),
            datetime(2026, 11, 11, 9, 45),
            True
        ),

        (
            datetime(2026, 11, 11, 9, 0),
            datetime(2026, 11, 11, 9, 30),
            datetime(2026, 11, 11, 9, 30),
            datetime(2026, 11, 11, 10, 0),
            False
        ),  
           
        (   # Fall 3:
            datetime(2026, 11 , 11, 8, 0),
            datetime(2026, 11 , 11, 9, 0),
            datetime(2026, 11 , 11, 10, 0),
            datetime(2026, 11 , 11, 11, 0),
            False

        ),

        (
            #Fall 4:
            datetime(2026, 11 , 11, 9, 0),
            datetime(2026, 11 , 11, 10, 0),
            datetime(2026, 11 , 11, 9, 15),
            datetime(2026, 11 , 11, 9, 45),
            True
        
        ),

        (   #Fall 5
            datetime(2026, 11 , 11, 9, 30),
            datetime(2026, 11 , 11, 10, 30),
            datetime(2026, 11 , 11, 9, 0),
            datetime(2026, 11 , 11, 10, 0),
            True
        )  
    ]

)


def test_ueberschneidungen_parametrisiert(
    start_a, ende_a, start_b, ende_b, erwartet
):

    assert überschneiden_sich(
        start_a, ende_a, start_b, ende_b
    ) == erwartet

@pytest.mark.parametrize(
    "start, ende, arbeit_start, arbeit_ende, erwartet", 
    [
        (
            time(9, 0),
            time(9, 30),
            time(8, 0),
            time(15, 0),
            True
        ),

        (
            time(7, 45),
            time(8, 15),
            time(8, 0),
            time(15, 0),
            False
        ),

        (
            time(14, 30),
            time(15, 0),
            time(8, 0),
            time(15,0),
            True
        ),

        (
            time(14, 45),
            time(15, 15),
            time(8, 0),
            time(15, 0),
            False
        )
    ]

)

def test_arbeitszeit_paramterisiert(
    start, ende, arbeit_start, arbeit_ende, erwartet
):
    assert liegt_in_arbeitszeit(
        start, ende, arbeit_start, arbeit_ende
    ) == erwartet


# Unterschiedliche Termindauer abprüfen 
# Ich schaue hier einfach ob die liegt_in_arbeitszeit methode funkt. 
@pytest.mark.parametrize(
    "start, ende, arbeit_start, arbeit_ende, erwartet", #Komma nicht vergessen, parametrize erwartet zwei argumente
    [
        (   #15 Minuten
            time(14, 45),
            time(15, 0),
            time(8, 0),
            time(15, 0),
            True
        ),

        (   #30 Minuten
            time(9, 45),
            time(10, 15),
            time(8, 0),
            time(15, 0),
            True
        ),

        (   #60 Minuten
            time(14, 30),
            time(15, 30),
            time(8, 0),
            time(15,0),
            False
        ),

        (   #120 Minuten
            time(12, 45),
            time(14, 45),
            time(8, 0),
            time(15, 0),
            True
        )
    ]

)

def test_arbeitszeit_unterschiedliche_dauer(
    start, ende, arbeit_start, arbeit_ende, erwartet
):
    assert liegt_in_arbeitszeit(
        start, ende, arbeit_start, arbeit_ende
    ) == erwartet


@pytest.mark.parametrize(
    "start, dauer, erwartet", 
    [
        (
            datetime(2026, 11, 19, 9, 0),
            15,
            datetime(2026, 11, 19, 9, 15)
            
        ),

        (

            datetime(2026, 11, 19, 10, 30),
            30,
            datetime(2026, 11, 19, 11, 0)

        ),

        (
            datetime(2026, 11, 19, 13, 45),
            90,
            datetime(2026, 11, 19, 15, 15)
        )
    ]
)

def test_berechne_terminende(
    start, dauer, erwartet
):
    assert berechne_terminende(
        start, dauer
    ) == erwartet

def test_generiere_startzeiten():

    ergebnis = generiere_startzeiten(
        datetime(2026, 11, 19, 8, 0),
        time(8, 0),
        time(10, 0),
        30
    )

    erwartet = [
        datetime(2026, 11, 19, 8, 0),
        datetime(2026, 11, 19, 8, 15),
        datetime(2026, 11, 19, 8, 30),
        datetime(2026, 11, 19, 8, 45),
        datetime(2026, 11, 19, 9, 0),
        datetime(2026, 11, 19, 9, 15),
        datetime(2026, 11, 19, 9, 30)
    ]

    assert ergebnis == erwartet


def test_filtere_belegte_startzeiten():

    startzeiten = [
        datetime(2026, 11, 19, 9, 0),
        datetime(2026, 11, 19, 9, 15),
        datetime(2026, 11, 19, 9, 30),
        datetime(2026, 11, 19, 9, 45),
        datetime(2026, 11, 19, 10, 0)
    ]

    bestehende_termine = [
        (
            datetime(2026, 11, 19, 9, 30),
            datetime(2026, 11, 19, 10, 0)
        )
    ]

    ergebnis = filtere_belegte_startzeiten(
        startzeiten,
        30,
        bestehende_termine
    )

    erwartet = [
        datetime(2026, 11, 19, 9, 0),
        datetime(2026, 11, 19, 10, 0)
    ]

    assert ergebnis == erwartet



@pytest.mark.parametrize("wert, erwartet", 
                         
    [
        (
            timedelta(hours = 8),
            time(8, 0, 0)

        ),

        (
            timedelta(hours = 8, minutes=30),
            time(8, 30, 0)

        ),
        
        (
            timedelta(hours = 14, minutes=25, seconds=15),
            time(14, 25, 15)
            
        ),

        (
            timedelta(hours = 0),
            time(0, 0, 0)
            
        ),
        
        (
            timedelta(hours = 23, minutes= 59, seconds= 59),
            time(23, 59, 59)
            
        ),
        
        (
            timedelta(hours = 1, minutes=1, seconds= 1),
            time(1, 1, 1)
            
        )
    ]

)


def test_timedelta_zu_time_gueltig(wert, erwartet):

    ergebnis = timedelta_zu_time(wert)

    assert ergebnis == erwartet


#Exception:

@pytest.mark.parametrize("wert", [
    timedelta(seconds=-1),
    timedelta(hours=24),
    timedelta(hours=25),
    timedelta(days=2)
    ]
)

def test_timedelta_zu_time_ungueltig(wert):

    with pytest.raises(ValueError):
        timedelta_zu_time(wert)
        

#Verwende Mock, da Datenbankzugriff 

mock_cursor = MagicMock() #--> Wichtig: Er führt keine echten Datenbankzugriffe durch. Er speichert aber die Aufrufe, sodass ich sie später überprüfen kann

# Testfall 1: Keine bestehenden Termine 

def test_lade_bestehende_termine_leer():

    mitarbeiter_id = 1
    datum = date(2026, 11, 25)

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
    {
        "start_at": datetime(2026, 11, 25, 8, 0),
        "ende_at": datetime(2026, 11, 25, 8, 30)
    }
]

    erwartet = [(
        datetime(2026, 11, 25, 8, 0), 
        datetime(2026, 11, 25, 8, 30)
    )
]


    ergebnis = lade_bestehende_termine(
        mitarbeiter_id, datum, mock_cursor
    )


    assert erwartet == ergebnis 





# Tetsfall 2: Ein bestehender Termin

def test_lade_einen_bestehenden_termin():

    mitarbeiter_id = 1
    datum = date(2026, 11, 25)

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
    {
        "start_at": datetime(2026, 11, 25, 8, 0),
        "ende_at": datetime(2026, 11, 25, 8, 30)
    },
]

    erwartet = [
        (
            datetime(2026, 11, 25, 8, 0), 
            datetime(2026, 11, 25, 8, 30)
        )
    ]


    ergebnis = lade_bestehende_termine(
        mitarbeiter_id, datum, mock_cursor
    )


    assert erwartet == ergebnis 

    mock_cursor.execute.assert_called_once()

    mock_cursor.fetchall.assert_called_once()

    mock_cursor.close.assert_not_called()




# Testfall 3: Mehrere bestandene Termine



def test_lade_mehrere_bestehende_termine():

    mitarbeiter_id = 1
    datum = date(2026, 11, 25)

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
    {
        "start_at": datetime(2026, 11, 25, 8, 0),
        "ende_at": datetime(2026, 11, 25, 8, 30)
    },

    {
        "start_at": datetime(2026, 11, 25, 10, 0),
        "ende_at": datetime(2026, 11, 25, 11, 0)
    },

    {
        "start_at": datetime(2026, 11, 25, 14, 0),
        "ende_at": datetime(2026, 11, 25, 14, 45)
    }
]

    erwartet = [
        (
            datetime(2026, 11, 25, 8, 0), 
            datetime(2026, 11, 25, 8, 30)
        ),
        (
            datetime(2026, 11, 25, 10, 0), 
            datetime(2026, 11, 25, 11, 0)
        ),

        (

            datetime(2026, 11, 25, 14, 0), 
            datetime(2026, 11, 25, 14, 45)

        )
    ]


    ergebnis = lade_bestehende_termine(
        mitarbeiter_id, datum, mock_cursor
    )


    assert erwartet == ergebnis 

    mock_cursor.execute.assert_called_once()
    mock_cursor.fetchall.assert_called_once()
    mock_cursor.close.assert_not_called()



# Testfall 4: SQL Paramter


def test_sql_parameter():

    mitarbeiter_id = 1
    datum = date(2026, 11, 25)

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []

    erwartete_sql_parameter = (
            mitarbeiter_id,
            datetime(2026, 11, 25, 0, 0),
            datetime(2026, 11, 26, 0, 0)
        )


    lade_bestehende_termine(
        mitarbeiter_id, datum, mock_cursor
    )
    
    mock_cursor.execute.assert_called_once()

    sql_parameter = mock_cursor.execute.call_args.args[1]

    assert erwartete_sql_parameter == sql_parameter 




# Testfall 5: Selbst erstellte Verbindung




def test_lade_termine_eigene_verbindung():


    mitarbeiter_id = 1
    datum = date(2026, 11, 25)
        

    mock_verbindung = MagicMock()
    mock_cursor = MagicMock()
    mock_verbindung.cursor.return_value = mock_cursor

    mock_cursor.fetchall.return_value = []

    

    with patch(
        "backend.booking_logic.datenbank_verbinden",
        return_value = mock_verbindung
    ):
        lade_bestehende_termine(
            mitarbeiter_id, datum
        )

    mock_verbindung.cursor.assert_called_once()
    mock_verbindung.close.assert_called_once()

    mock_cursor.execute.assert_called_once()
    mock_cursor.fetchall.assert_called_once()
    mock_cursor.close.assert_called_once()




def test_lade_termine_eigene_verbindung():


    mitarbeiter_id = 1
    datum = date(2026, 11, 25)
        

    mock_verbindung = MagicMock()
    mock_cursor = MagicMock()
    mock_verbindung.cursor.return_value = mock_cursor

    mock_cursor.execute.side_effect = RuntimeError(
        "Simulierter Datenbankfehler"
    )

    with patch(
        "backend.booking_logic.datenbank_verbinden",
        return_value = mock_verbindung
    ):
        with pytest.raises(RuntimeError, match="Simulierter Datenbankfehler"):
            lade_bestehende_termine(mitarbeiter_id, datum)


    mock_verbindung.cursor.assert_called_once()
    mock_cursor.execute.assert_called_once()
    mock_cursor.fetchall.assert_not_called()

    mock_cursor.close.assert_called_once()
    mock_verbindung.close.assert_called_once()




