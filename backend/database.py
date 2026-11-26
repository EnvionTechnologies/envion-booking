import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

PROJEKT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJEKT_ROOT / ".env")


def datenbank_verbinden():
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=10,
        use_pure = True
    )

# Was passiert hier:

 
#load_dotenv() lädt die Konfiguration aus der .env-Datei.

#os.environ liest die entsprechenden Umgebungsvariablen.

#mysql.connector.connect() verbindet FastAPI mit MySQL unter Verwendung des neuen eingeschränkten Benutzers.

#connection_timeout=10 begrenzt die Wartezeit beim Verbindungsaufbau.