"""Backend regression tests; isolated SQLite settings and mocked MySQL only."""
from datetime import date, datetime, time
from unittest.mock import MagicMock, patch
import json
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException
import asyncio
from types import SimpleNamespace

class TestClient:
    __test__ = False

    def __init__(self, app):
        self.app = app

    def request(self, method, path, payload=None):
        async def run():
            messages = []
            async def receive():
                return {'type':'http.request','body':json.dumps(payload).encode() if payload is not None else b'', 'more_body':False}
            async def send(message):
                messages.append(message)
            await self.app({'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':method,'scheme':'http','path':path,'raw_path':path.encode(),'query_string':b'','root_path':'','headers':[(b'content-type',b'application/json')],'server':('test',80),'client':('test',123)}, receive, send)
            body = b''.join(m.get('body',b'') for m in messages)
            return SimpleNamespace(status_code=messages[0]['status'],json=lambda:json.loads(body))
        return asyncio.run(run())

    def get(self, path):
        return self.request('GET',path)

    def put(self, path, json):
        return self.request('PUT',path,json)

    def post(self, path, json):
        return self.request('POST',path,json)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import main
import booking_logic as booking
import daily_breaks as rules


@pytest.fixture(autouse=True)
def isolated_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(rules, 'STORE', tmp_path / 'rules.sqlite3')
    monkeypatch.setattr(rules, 'LEGACY', tmp_path / 'legacy.json')


def test_persistence_revision_validation_and_empty_list():
    client = TestClient(main.app)
    assert client.get('/daily-breaks').json() == {'breaks': [], 'revision': 0}
    payload = {'breaks': [{'start': '12:00', 'end': '12:30'}], 'revision': 0}
    assert client.put('/daily-breaks', json=payload).status_code == 200
    assert client.get('/daily-breaks').json()['breaks'] == payload['breaks']
    assert client.put('/daily-breaks', json=payload).status_code == 409
    for pauses in [[{'start':'12:30','end':'12:00'}], [{'start':'25:00','end':'26:00'}],
                   [{'start':'12:00','end':'13:00'},{'start':'12:30','end':'14:00'}]]:
        assert client.put('/daily-breaks', json={'breaks':pauses,'revision':1}).status_code == 422
    assert client.put('/daily-breaks', json={'breaks':[],'revision':True}).status_code == 422
    assert client.put('/daily-breaks', json={'breaks':[],'revision':1}).json() == {'breaks':[], 'revision':2}


def test_migration_and_corrupt_storage():
    rules.LEGACY.write_text(json.dumps({'breaks':[{'start':'12:00','end':'12:30'}],'revision':4}))
    assert rules.read_breaks()['revision'] == 4
    rules.LEGACY.write_text('broken')  # imported once only
    assert rules.read_breaks()['revision'] == 4
    rules.STORE.write_bytes(b'broken')
    with pytest.raises(HTTPException) as error:
        rules.read_breaks()
    assert error.value.status_code == 503


@pytest.mark.parametrize('start,duration,expected', [('11:15',45,False),('11:16',45,True),('12:00',15,True),('12:30',45,False)])
def test_pause_boundaries(start, duration, expected):
    assert rules.overlaps_break('2027-03-28T'+start+':00',duration,[{'start':'12:00','end':'12:30'}]) is expected


def test_next_day_pause():
    assert rules.overlaps_break('2027-01-01T23:30:00',60,[{'start':'00:00','end':'00:15'}])


def test_availability_filters_complete_duration_for_every_member():
    rules.save_breaks([{'start':'12:00','end':'12:30'}], 0)
    with patch.object(booking, 'lade_arbeitszeiten', return_value=[(time(11),time(14))]), patch.object(booking, 'lade_bestehende_termine', return_value=[]), patch.object(booking, 'lade_abwesenheiten', return_value=[]):
        for member in [1,2,999]:
            slots = booking.berechne_verfuegbare_startzeiten(member,date(2027,1,12),45)
            assert datetime(2027,1,12,11,15) in slots
            assert datetime(2027,1,12,11,30) not in slots
            assert datetime(2027,1,12,12,30) in slots


@pytest.mark.parametrize('start,expected', [('11:15',201),('11:30',409),('12:30',201)])
def test_direct_backend_booking_obeys_breaks(start, expected):
    rules.save_breaks([{'start':'12:00','end':'12:30'}],0)
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchone.side_effect = [{'id':1}, {'id':7,'preis':49,'dauer_minuten':45}, {'id':9}]
    cursor.lastrowid = 101
    with patch.object(booking,'datenbank_verbinden',return_value=connection), patch.object(booking,'lade_arbeitszeiten',return_value=[(time(9),time(17))]), patch.object(booking,'lade_abwesenheiten',return_value=[]), patch.object(booking,'lade_bestehende_termine',return_value=[]):
        response = TestClient(main.app).post('/termine',json={'kunde_id':1,'mitarbeiter_id':9,'service_id':7,'start_at':'2027-01-12T'+start+':00'})
    assert response.status_code == expected
    assert connection.commit.call_count == (1 if expected == 201 else 0)
    assert connection.rollback.call_count == (1 if expected == 409 else 0)


def test_rule_updates_wait_for_booking_snapshot():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    rules.read_breaks()
    started = Event()
    def update():
        started.set()
        return rules.save_breaks([{'start':'12:00','end':'12:30'}],0)
    with ThreadPoolExecutor() as pool:
        with rules.rules_transaction():
            future = pool.submit(update)
            assert started.wait(2)
            assert not future.done()
        assert future.result(timeout=3)['revision'] == 1


def test_appointments_endpoint_serializes_existing_rows():
    from contextlib import contextmanager
    cursor = MagicMock()
    from decimal import Decimal
    cursor.fetchall.return_value = [{'id':101,'kunde_id':1,'mitarbeiter_id':9,'service_id':7,'start_at':datetime(2026,11,18,9),'ende_at':datetime(2026,11,18,10),'status':'gebucht','preis_snapshot':Decimal('49.00'),'kunde_name':'Test','mitarbeiter_name':'Team','service_name':'Beratung'}]
    @contextmanager
    def database():
        yield None, cursor
    with patch.object(main,'service_db',database):
        response = TestClient(main.app).get('/termine')
        assert response.status_code == 200
        assert response.json()[0]['start_at'] == '2026-11-18T09:00:00'
        assert response.json()[0]['kunde_name'] == 'Test'
        sql = cursor.execute.call_args.args[0]
        assert 'LEFT JOIN' in sql and 'WHERE' not in sql
        cursor.fetchall.return_value = []
        assert TestClient(main.app).get('/termine').json() == []

@pytest.mark.parametrize('affected,status', [(1,204),(0,404)])
def test_delete_appointment_endpoint(affected, status):
    from contextlib import contextmanager
    connection, cursor = MagicMock(), MagicMock()
    cursor.rowcount = affected
    @contextmanager
    def database():
        yield connection, cursor
    with patch.object(main,'service_db',database):
        response = TestClient(main.app).request('DELETE','/termine/101')
    assert response.status_code == status
    assert cursor.execute.call_args.args[1] == (101,)
    assert connection.commit.call_count == affected
