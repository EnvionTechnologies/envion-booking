"""Backend-owned daily breaks. SQLite serializes rule changes and bookings locally."""
from contextlib import contextmanager
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
import json
import os
import re
import sqlite3
from fastapi import HTTPException

STORE = Path(os.environ.get('ENVION_BREAKS_DB', Path(__file__).with_name('daily-breaks.sqlite3')))
LEGACY = Path(__file__).with_name('.daily-breaks.json')

def validate_breaks(value):
    if not isinstance(value, list) or len(value) > 50:
        raise ValueError('Bitte höchstens 50 Pausen angeben.')
    result = []
    for row in value:
        if not isinstance(row, dict) or set(row) != {'start', 'end'}:
            raise ValueError('Jede Pause benötigt Beginn und Ende.')
        if any(not isinstance(row[key], str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', row[key]) for key in ('start', 'end')):
            raise ValueError('Pausen benötigen Uhrzeiten im Format HH:MM.')
        if row['start'] >= row['end']:
            raise ValueError('Das Ende jeder Pause muss nach dem Beginn liegen.')
        result.append(dict(row))
    result.sort(key=lambda row: row['start'])
    if any(a['end'] > b['start'] for a, b in zip(result, result[1:])):
        raise ValueError('Die Pausen dürfen sich nicht überschneiden.')
    return result


def overlaps_break(start, duration, breaks):
    start = datetime.fromisoformat(start)
    if start.tzinfo is not None or not isinstance(duration, int) or isinstance(duration, bool) or not 0 < duration <= 1440:
        raise ValueError('Ungültige Terminzeit oder Dauer.')
    end = start + timedelta(minutes=duration)
    day = start.date()
    while day <= end.date():
        for pause in breaks:
            pause_start = datetime.fromisoformat(f"{day}T{pause['start']}")
            pause_end = datetime.fromisoformat(f"{day}T{pause['end']}")
            if start < pause_end and end > pause_start:
                return True
        day += timedelta(days=1)
    return False



@contextmanager
def rules_transaction():
    connection = None
    try:
        connection = sqlite3.connect(STORE, timeout=10)
        connection.execute('CREATE TABLE IF NOT EXISTS rules (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)')
        connection.execute('BEGIN IMMEDIATE')
        row = connection.execute('SELECT payload FROM rules WHERE id=1').fetchone()
        if row is None:
            initial = json.loads(LEGACY.read_text()) if LEGACY.exists() else {'breaks': [], 'revision': 0}
            initial['breaks'] = validate_breaks(initial['breaks'])
            if type(initial['revision']) is not int or initial['revision'] < 0:
                raise ValueError('Ungültige Revision')
            connection.execute('INSERT INTO rules VALUES (1, ?)', (json.dumps(initial),))
            row = (json.dumps(initial),)
        current = json.loads(row[0])
        current['breaks'] = validate_breaks(current['breaks'])
        if type(current['revision']) is not int or current['revision'] < 0:
            raise ValueError('Ungültige Revision')
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError) as error:
        if connection is not None:
            connection.close()
        raise HTTPException(503, 'Die Pausenkonfiguration ist nicht verfügbar.') from error
    try:
        yield connection, current
        connection.commit()
    finally:
        connection.close()


def read_breaks():
    with rules_transaction() as (_, current):
        return current


def save_breaks(breaks, revision):
    try:
        pauses = validate_breaks(breaks)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    with rules_transaction() as (connection, current):
        if revision != current['revision']:
            raise HTTPException(409, 'Die Pausen wurden inzwischen geändert. Bitte öffne den Dialog erneut.')
        updated = {'breaks': pauses, 'revision': revision + 1}
        connection.execute('UPDATE rules SET payload=? WHERE id=1', (json.dumps(updated),))
        return updated


def with_break_rules(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        # Keep the rule snapshot locked until the MySQL booking has committed.
        with rules_transaction() as (_, current):
            return function(*args, **kwargs, daily_breaks=current['breaks'])
    return wrapped
