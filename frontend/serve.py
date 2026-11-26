#!/usr/bin/env python3
"""Local frontend server with FastAPI proxy.

Serves only explicitly public frontend files and forwards /api to FastAPI.
Usage: python3 frontend/serve.py [--port 3000] [--api http://127.0.0.1:8000]
"""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import mimetypes
import os
import re
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
PUBLIC_FILES = {'index.html', 'styles.css', 'app.js', 'api.js', 'domain.js'}
API_ROUTES = re.compile(r'^/(?:services(?:/\d+(?:/mitarbeiter)?)?|mitarbeiter(?:/\d+(?:/(?:services(?:/\d+)?|arbeitszeiten|abwesenheiten))?)?|mitarbeiter-services|arbeitszeiten(?:/\d+)?|abwesenheiten(?:/\d+)?|verfuegbare-termine|termine(?:/\d+)?|daily-breaks|kunden|openapi\.json)$')
MAX_BODY = 1024 * 1024


class FrontendHandler(BaseHTTPRequestHandler):
    api_origin = 'http://127.0.0.1:8000'

    def _send(self, status, content=b'', content_type='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if self.command != 'HEAD':
            try:
                self.wfile.write(content)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _error(self, status, detail):
        self._send(status, json.dumps({'detail': detail}).encode())

    def _handle(self):
        # Local development only. Reject arbitrary Host/Origin values.
        host = self.headers.get('Host', '')
        allowed_hosts = ('127.0.0.1', 'localhost', '172.17.244.107', '192.168.178.113')

        if host.split(':')[0] not in allowed_hosts:
            return self._error(403, 'Dieser Entwicklungsserver ist nur lokal erreichbar.')
        origin = self.headers.get('Origin')
        if origin and origin != f'http://{host}':
            return self._error(403, 'Anfragen fremder Webseiten sind nicht erlaubt.')
        path = urllib.parse.urlsplit(self.path).path
        if path.startswith('/api/'):
            api_path = path[4:]
            if not API_ROUTES.fullmatch(api_path):
                return self._error(404, 'Diese Schnittstelle gehört nicht zum vorhandenen Backend.')
            return self._proxy(api_path)
        if self.command not in ('GET', 'HEAD'):
            return self._error(405, 'Für Frontend-Dateien sind nur GET und HEAD erlaubt.')
        relative = urllib.parse.unquote(path).lstrip('/') or 'index.html'
        candidate = (ROOT / relative).resolve()
        is_asset = relative.startswith('assets/') and candidate.is_relative_to(ROOT / 'assets')
        if relative not in PUBLIC_FILES and not is_asset:
            return self._error(404, 'Datei nicht gefunden.')
        if not candidate.is_file():
            return self._error(404, 'Datei nicht gefunden.')
        mime = mimetypes.guess_type(candidate.name)[0] or 'application/octet-stream'
        if candidate.suffix == '.js':
            mime = 'text/javascript'
        self._send(200, candidate.read_bytes(), mime)

    def _proxy(self, path):
        if self.command not in ('GET', 'HEAD', 'POST', 'PUT', 'DELETE'):
            return self._error(405, 'Diese Methode wird nicht unterstützt.')
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self._error(400, 'Ungültige Anfragegröße.')
        if not 0 <= size <= MAX_BODY:
            return self._error(413, 'Die Anfrage ist zu groß.')
        body = self.rfile.read(size) if size else None          #self.rfile enthält eingehenden datenstrom der anfrage 
        query = urllib.parse.urlsplit(self.path).query          
        url = self.api_origin + path + (f'?{query}' if query else '')   #hier wird die url erzeugt, die die anfrage weiterleiten soll
        headers = {'Accept': 'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        request = urllib.request.Request(url, data=body, headers=headers, method=self.command)  #python erstellt praktisch die adresse, wohin das paket versendet werden soll (Request Objekt)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                self._send(response.status, response.read(), response.headers.get('Content-Type', 'application/json'))
        except urllib.error.HTTPError as error:
            self._send(error.code, error.read(), error.headers.get('Content-Type', 'application/json'))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            self._error(502, 'FastAPI ist nicht erreichbar. Bitte prüfe den Serverstatus.')

    do_GET = _handle
    do_HEAD = _handle
    do_POST = _handle
    do_PUT = _handle
    do_DELETE = _handle
    do_OPTIONS = _handle


def main():
    parser = ArgumentParser(description='envion: lokales Frontend mit FastAPI-Weiterleitung')
    parser.add_argument('--port', type=int, default=3000)
    parser.add_argument('--api', default=os.environ.get('ENVION_API_URL', 'http://127.0.0.1:8000'))
    args = parser.parse_args()
    parsed = urllib.parse.urlsplit(args.api)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        parser.error('--api muss eine HTTP(S)-Adresse ohne Zugangsdaten, Query oder Fragment sein.')
    FrontendHandler.api_origin = args.api.rstrip('/')
    server = ThreadingHTTPServer(('0.0.0.0', args.port), FrontendHandler)
    print(f'\nenvion ist bereit: http://127.0.0.1:{server.server_port}', flush=True)
    print(f'FastAPI-Verbindung: {FrontendHandler.api_origin}', flush=True)
    print('Arbeitsbereich: /#admin (lokaler Zugang ohne Benutzeranmeldung)', flush=True)
    print('Nur lokale Entwicklung. Beenden mit Strg+C.\n', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nenvion beendet.')
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
