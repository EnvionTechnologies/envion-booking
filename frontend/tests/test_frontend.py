"""Isolated checks: frontend-only server, API contract forwarding and JS behavior."""
import ctypes
import importlib.util
import json
from pathlib import Path
import re
import threading
import tempfile
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('envion_serve', ROOT / 'serve.py')
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


class MockAPI(BaseHTTPRequestHandler):
    calls = []

    def handle_api(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        self.calls.append((self.command, self.path, json.loads(body) if body else None))
        if self.path == '/services/999':
            status, data = 409, {'detail': 'Datenbankkonflikt'}
        elif self.path == '/services/7' and self.command == 'GET':
            status, data = 200, {'id':7,'name':'Beratung','dauer_minuten':45,'preis':'49.00'}
        elif self.path.startswith('/verfuegbare-termine?'):
            status, data = 200, {'mitarbeiter_id': 9, 'service_id': 7, 'datum': '2027-01-12', 'dauer_minuten': 45, 'verfuegbare_startzeiten': ['2027-01-12T09:15:00']}
        elif self.path == '/services/7/mitarbeiter':
            status, data = 200, [{'id': 9, 'name': 'Testmitarbeiter'}]
        elif self.path == '/termine' and self.command == 'POST':
            status, data = 201, {'termin_id': 101, **json.loads(body), 'ende_at': '2027-01-12T10:00:00', 'status': 'gebucht'}
        elif self.command == 'DELETE':
            status, data = 204, None
        elif self.command in ('POST', 'PUT'):
            status, data = 201 if self.command == 'POST' else 200, {'id': 7, **json.loads(body)}
        else:
            status, data = 200, [{'id': 1, 'name': 'Beratung', 'preis': '49.00', 'dauer_minuten': 30}]
        payload = json.dumps(data).encode() if data is not None else b''
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = do_PUT = do_DELETE = handle_api
    def log_message(self, *_): pass


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = ThreadingHTTPServer(('127.0.0.1', 0), MockAPI)
        handler = type('QuietFrontend', (serve.FrontendHandler,), {
            'api_origin': f'http://127.0.0.1:{cls.backend.server_port}',
            'log_message': lambda *args: None,
        })
        cls.frontend = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        cls.base = f'http://127.0.0.1:{cls.frontend.server_port}'
        for server in (cls.backend, cls.frontend):
            threading.Thread(target=server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        for server in (cls.frontend, cls.backend):
            server.shutdown()
            server.server_close()

    def test_daily_breaks_are_forwarded_to_backend(self):
        payload = {'breaks':[{'start':'12:00','end':'12:30'}], 'revision':0}
        self.assertEqual(self.request('/api/daily-breaks','PUT',payload)[0],200)
        self.assertEqual(MockAPI.calls[-1], ('PUT','/daily-breaks',payload))
        self.assertEqual(self.request('/api/daily-breaks')[0],200)
        self.assertEqual(MockAPI.calls[-1][:2], ('GET','/daily-breaks'))
        self.assertEqual(self.request('/frontend-api/daily-breaks')[0],404)
        self.assertEqual(self.request('/.daily-breaks.json')[0],404)

    def test_appointment_delete_is_forwarded(self):
        self.assertEqual(self.request('/api/termine/101','DELETE')[0],204)
        self.assertEqual(MockAPI.calls[-1][:2], ('DELETE','/termine/101'))

    def test_appointment_list_is_forwarded(self):
        self.assertEqual(self.request('/api/termine')[0],200)
        self.assertEqual(MockAPI.calls[-1][:2], ('GET','/termine'))

    def request(self, path, method='GET', body=None, headers=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=headers or {})
        try:
            response = urllib.request.urlopen(req, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read(), response.headers

    def test_public_files_and_module_mime(self):
        for path in ['/', '/app.js', '/api.js', '/domain.js', '/styles.css', '/assets/favicon.svg']:
            with self.subTest(path=path):
                status, body, headers = self.request(path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                if path.endswith('.js'):
                    self.assertIn('javascript', headers['Content-Type'])

    def test_private_files_are_never_served(self):
        for path in ['/.env', '/database.py', '/serve.py', '/tests/test_frontend.py', '/../database.py', '/assets/../../database.py', '/assets/%2e%2e/serve.py', '/README.md']:
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 404)

    def test_existing_contract_reads_and_mutations(self):
        record = {'name': 'Testleistung', 'preis': 55.5, 'dauer_minuten': 45}
        status, body, _ = self.request('/api/services')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)[0]['name'], 'Beratung')
        status, body, _ = self.request('/api/services', 'POST', record)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body), {'id': 7, **record})
        self.assertEqual(MockAPI.calls[-1], ('POST', '/services', record))
        self.assertEqual(self.request('/api/services/7', 'PUT', record)[0], 200)
        status, body, _ = self.request('/api/services/7', 'DELETE')
        self.assertEqual((status, body), (204, b''))

    def test_new_booking_routes_and_query_are_forwarded_unchanged(self):
        status, body, _ = self.request('/api/services/7/mitarbeiter')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), [{'id': 9, 'name': 'Testmitarbeiter'}])
        route = '/verfuegbare-termine?mitarbeiter_id=9&service_id=7&datum=2027-01-12'
        status, body, _ = self.request('/api' + route)
        self.assertEqual(status, 200)
        self.assertEqual(MockAPI.calls[-1], ('GET', route, None))
        self.assertEqual(json.loads(body)['verfuegbare_startzeiten'], ['2027-01-12T09:15:00'])
        payload = {'kunde_id': 81, 'mitarbeiter_id': 9, 'service_id': 7, 'start_at': '2027-01-12T09:15:00'}
        status, body, _ = self.request('/api/termine', 'POST', payload)
        self.assertEqual(status, 201)
        self.assertEqual(MockAPI.calls[-1], ('POST', '/termine', payload))
        self.assertEqual(json.loads(body)['termin_id'], 101)

    def test_backend_conflicts_are_preserved(self):
        status, body, _ = self.request('/api/services/999', 'DELETE')
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)['detail'], 'Datenbankkonflikt')

    def test_guest_creation_is_forwarded_to_existing_backend(self):
        payload = {'name': 'Gastkontakt', 'email': 'guest@example.com'}
        status, _, _ = self.request('/api/kunden', 'POST', payload)
        self.assertEqual(status, 201)
        self.assertEqual(MockAPI.calls[-1], ('POST', '/kunden', payload))

    def test_no_invented_api_endpoints(self):
        for path in ['/api/login', '/api/termine/1/unknown', '/api/messages', '/api/kunden/1', '/api/mitarbeiter/1/services/2/mitarbeiter', '/api/../database.py']:
            self.assertEqual(self.request(path)[0], 404)

    def test_rejects_foreign_origin_and_host(self):
        self.assertEqual(self.request('/api/services', 'POST', {}, {'Origin': 'https://other.example'})[0], 403)
        self.assertEqual(self.request('/', headers={'Host': 'other.example'})[0], 403)

    def test_backend_unavailable_is_explicit(self):
        # Reserve and close a port to test the error path without contacting real FastAPI.
        temporary = ThreadingHTTPServer(('127.0.0.1', 0), MockAPI)
        port = temporary.server_port
        temporary.server_close()
        handler = self.frontend.RequestHandlerClass
        previous = handler.api_origin
        try:
            handler.api_origin = f'http://127.0.0.1:{port}'
            status, body, _ = self.request('/api/services')
            self.assertEqual(status, 502)
            self.assertIn('FastAPI ist nicht erreichbar', json.loads(body)['detail'])
        finally:
            handler.api_origin = previous


class JavaScriptCore:
    def __init__(self):
        self.lib = ctypes.CDLL('/System/Library/Frameworks/JavaScriptCore.framework/JavaScriptCore')
        ptr = ctypes.c_void_p
        bindings = {
            'JSGlobalContextCreate': ([ptr], ptr),
            'JSGlobalContextRelease': ([ptr], None),
            'JSStringCreateWithUTF8CString': ([ctypes.c_char_p], ptr),
            'JSStringRelease': ([ptr], None),
            'JSStringGetMaximumUTF8CStringSize': ([ptr], ctypes.c_size_t),
            'JSStringGetUTF8CString': ([ptr, ctypes.c_char_p, ctypes.c_size_t], ctypes.c_size_t),
            'JSEvaluateScript': ([ptr, ptr, ptr, ptr, ctypes.c_int, ctypes.POINTER(ptr)], ptr),
            'JSCheckScriptSyntax': ([ptr, ptr, ptr, ctypes.c_int, ctypes.POINTER(ptr)], ctypes.c_bool),
            'JSValueToStringCopy': ([ptr, ptr, ctypes.POINTER(ptr)], ptr),
        }
        for name, (args, result) in bindings.items():
            fn = getattr(self.lib, name)
            fn.argtypes, fn.restype = args, result
        self.context = self.lib.JSGlobalContextCreate(None)

    def string(self, value):
        js = self.lib.JSValueToStringCopy(self.context, value, None)
        size = self.lib.JSStringGetMaximumUTF8CStringSize(js)
        buffer = ctypes.create_string_buffer(size)
        self.lib.JSStringGetUTF8CString(js, buffer, size)
        self.lib.JSStringRelease(js)
        return buffer.value.decode()

    def evaluate(self, code, syntax=False):
        text = self.lib.JSStringCreateWithUTF8CString(code.encode())
        error = ctypes.c_void_p()
        if syntax:
            result = self.lib.JSCheckScriptSyntax(self.context, text, None, 1, ctypes.byref(error))
        else:
            result = self.lib.JSEvaluateScript(self.context, text, None, None, 1, ctypes.byref(error))
        self.lib.JSStringRelease(text)
        if error.value:
            raise AssertionError(self.string(error))
        return result if syntax else self.string(result)

    def close(self):
        self.lib.JSGlobalContextRelease(self.context)


def plain_module(name):
    code = (ROOT / name).read_text()
    code = re.sub(r'^import .*?;\s*$', '', code, flags=re.M)
    return re.sub(r'^export ', '', code, flags=re.M)


class JavaScriptTests(unittest.TestCase):
    def setUp(self):
        try:
            self.js = JavaScriptCore()
        except OSError:
            self.skipTest('JavaScriptCore ist nur auf macOS verfügbar.')
        self.addCleanup(self.js.close)

    def assertJS(self, expression):
        self.assertEqual(self.js.evaluate(f'Boolean({expression})'), 'true', expression)

    def boot(self):
        self.js.evaluate('''
          const ui = {}, handlers = {};
          const node = () => ({innerHTML:'',textContent:'',open:false,isConnected:true,dataset:{},
            classList:{add(){},remove(){},toggle(){return true;}}, close(){this.open=false;}, showModal(){this.open=true;},
            querySelector(){return null;}, scrollIntoView(){}, append(){}, setAttribute(){}, focus(){}, click(){}});
          for(const key of ['#app','#modal','#toast']) ui[key]=node();
          const document = {querySelector:key=>ui[key] || null, addEventListener:(name, handler)=>handlers[name]=handler,
            createElement:node, title:'', activeElement:null};
          const location = {hash:'#home'};
          const window = {scrollTo(){}, addEventListener(){}};
          const storage = {};
          const sessionStorage = {getItem:key=>storage[key] || null,setItem:(key,value)=>storage[key]=value};
          const localStorage = {getItem(){throw new Error('Business data must not read Local Storage');},setItem(){throw new Error('Business data must not write Local Storage');}};
          function setTimeout(){return 1;} function clearTimeout(){}
          class AbortController { constructor(){ this.signal={aborted:false,addEventListener(){},removeEventListener(){}}; } abort(){this.signal.aborted=true;} }
          class TextEncoder { encode(value){return unescape(encodeURIComponent(value)).split('').map(c=>c.charCodeAt(0));} }
          function FormData(form){return Object.entries(form.values);}
          function testForm(id, values, dataset={}) { const error=node(), button=node(); return {...node(),id,values,dataset,reportValidity:()=>true,querySelector:key=>key==='.form-error'?error:button}; }
          const calls = [], waiting = [];
          function fetch(url,options) { calls.push({url,options}); return new Promise((resolve,reject)=>waiting.push({url,options,resolve,reject})); }
          function reply(value,status=200,index=0) { const entry=waiting.splice(index,1)[0]; entry.resolve({status,ok:status>=200 && status<300,json:()=>Promise.resolve(value)}); }
          function failNetwork(index=0) {waiting.splice(index,1)[0].reject(new Error('offline'));}
          const serviceFixture = [{id:7,name:'Integrationstest',preis:'45.00',dauer_minuten:45}];
          const memberFixture = [{id:9,name:'Testmitarbeiter'}];
          const slotFixture = {mitarbeiter_id:9,service_id:7,datum:'2027-01-12',dauer_minuten:45,verfuegbare_startzeiten:['2027-01-12T09:15:00','2027-01-12T10:00:00']};
          const bookingFixture = {termin_id:101,kunde_id:81,mitarbeiter_id:9,service_id:7,start_at:'2027-01-12T09:15:00',ende_at:'2027-01-12T10:00:00',status:'gebucht'};
        ''')
        for name in ['domain.js','api.js','app.js']:
            self.js.evaluate(plain_module(name))

    def prepare_booking(self):
        self.boot()
        self.js.evaluate("state.services.items=serviceFixture; state.services.loaded=true; booking.service=7; booking.day='2027-01-12'; location.hash='#book'; action({dataset:{action:'booking-next'}});")
        self.assertJS("waiting[0].url === '/api/services/7/mitarbeiter'")
        self.js.evaluate('reply(memberFixture);')
        self.assertJS("waiting[0].url === '/api/verfuegbare-termine?mitarbeiter_id=9&service_id=7&datum=2027-01-12'")
        self.js.evaluate('reply(slotFixture);')
        self.js.evaluate("action({dataset:{action:'select-time',value:slotFixture.verfuegbare_startzeiten[0]}}); action({dataset:{action:'booking-next'}});")
        self.assertJS('booking.step === 3 && readySlot()')
        self.js.evaluate("bookingCustomer={id:81,name:'Testperson',email:'guest@example.com'};")

    def test_all_javascript_parses(self):
        for name in ['api.js','domain.js','app.js']:
            with self.subTest(module=name):
                self.assertTrue(self.js.evaluate(plain_module(name),syntax=True))

    def test_no_demo_fallback_and_no_customer_local_storage(self):
        self.boot()
        self.assertJS("ui['#app'].innerHTML.includes('Deine Zeit.')")
        self.js.evaluate("location.hash='#book'; loadCatalog();")
        self.assertJS("ui['#app'].innerHTML.includes('Daten werden geladen')")
        self.js.evaluate('failNetwork();')
        self.assertJS('state.services.items.length === 0 && Boolean(state.services.error)')
        self.assertJS("!ui['#app'].innerHTML.includes('Erstberatung') && !ui['#app'].innerHTML.includes('envion-demo')")

    def test_exact_booking_payload_success_and_refreshed_slots(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); submitBooking({name:'Testperson',email:'guest@example.com'});")
        self.assertJS("calls.filter(call=>call.url==='/api/termine').length === 1")
        body=json.loads(self.js.evaluate('calls.at(-1).options.body'))
        self.assertEqual(body,{'kunde_id':81,'mitarbeiter_id':9,'service_id':7,'start_at':'2027-01-12T09:15:00'})
        self.js.evaluate('reply(bookingFixture,201);')
        self.assertJS("ui['#app'].innerHTML.includes('erfolgreich gebucht') && completedBooking.termin_id===101")
        self.assertJS("waiting[0].url.startsWith('/api/verfuegbare-termine?')")
        self.js.evaluate("reply({...slotFixture,verfuegbare_startzeiten:['2027-01-12T10:00:00']});")
        self.assertJS("slots.items.length===1 && !slots.items.includes('2027-01-12T09:15:00')")
        self.assertJS('!pendingMarker() && !submitting && !bookingOutcomeUnknown')
        self.assertJS("calendarFile(completedBooking).includes('UID:envion-101@booking.local')")
        self.assertJS("!calendarFile(completedBooking).includes('DEMO')")

    def test_booking_conflict_keeps_customer_and_reloads_availability(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); reply({detail:'Termin überschneidet sich!'},409);")
        self.assertJS("waiting[0].url.startsWith('/api/verfuegbare-termine?')")
        self.js.evaluate("reply({...slotFixture,verfuegbare_startzeiten:['2027-01-12T10:00:00']});")
        self.assertJS("completedBooking===null && booking.step===2 && booking.start==='' && booking.details.name==='Testperson' && booking.details.email==='guest@example.com'")
        self.assertJS("bookingError.includes('überschneidet') && !bookingOutcomeUnknown && !pendingMarker()")

    def test_deleted_guest_is_rejected_without_false_confirmation(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); reply({detail:'Kunde existiert nicht'},409);")
        self.js.evaluate('reply(slotFixture);')
        self.assertJS("booking.step===3 && readySlot() && bookingError.includes('Kontaktdaten') && bookingCustomer===null")
        self.assertJS('!bookingOutcomeUnknown && completedBooking===null')

    def test_timeout_after_post_prevents_automatic_or_manual_resubmit(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); failNetwork();")
        self.assertJS('bookingOutcomeUnknown && pendingMarker() && !submitting')
        self.assertJS("ui['#app'].innerHTML.includes('Buchungsstatus')")
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'});")
        self.assertJS("calls.filter(call=>call.url==='/api/termine').length===1")

    def test_unknown_pending_marker_survives_reload(self):
        self.boot()
        self.js.evaluate("sessionStorage.setItem('envion.booking.pending','1');")
        self.assertJS('pendingMarker()')

    def test_disabled_pending_form_does_not_erase_customer_on_error(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); ui['#booking-form']={tagName:'FORM',querySelector:()=>({disabled:true,value:'81'})}; reply({detail:'Ungültige Eingabe'},422);")
        self.assertJS("booking.details.name==='Testperson' && booking.details.email==='guest@example.com' && !submitting && !bookingOutcomeUnknown")

    def test_malformed_confirmation_never_claims_success(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); reply({...bookingFixture,kunde_id:999},201);")
        self.assertJS('bookingOutcomeUnknown && completedBooking===null')
        self.assertJS("!ui['#app'].innerHTML.includes('erfolgreich gebucht')")

    def test_slot_refresh_failure_does_not_erase_saved_booking(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'}); reply(bookingFixture,201);")
        self.js.evaluate("failNetwork();")
        self.assertJS('completedBooking.termin_id===101 && !bookingOutcomeUnknown && !pendingMarker()')
        self.assertJS("ui['#app'].innerHTML.includes('Deine Buchung ist gespeichert.')")
        self.js.evaluate("submitBooking({name:'Testperson',email:'guest@example.com'});")
        self.assertJS("calls.filter(call=>call.url==='/api/termine').length===1")

    def test_late_availability_cannot_override_new_day(self):
        self.prepare_booking()
        self.js.evaluate("booking.day='2027-01-13'; loadSlots(); booking.day='2027-01-14'; loadSlots();")
        self.assertJS('waiting.length===2')
        self.js.evaluate("reply({...slotFixture,datum:'2027-01-14',verfuegbare_startzeiten:['2027-01-14T12:15:00']},200,1);")
        self.js.evaluate("reply({...slotFixture,datum:'2027-01-13',verfuegbare_startzeiten:['2027-01-13T09:00:00']});")
        self.assertJS("slots.items[0]==='2027-01-14T12:15:00' && slots.key===slotKey(booking)")

    def test_late_members_cannot_override_new_service(self):
        self.boot()
        self.js.evaluate('booking.service=7; loadMembers(); booking.service=8; loadMembers();')
        self.js.evaluate('reply([],200,1); reply(memberFixture);')
        self.assertJS('members.service===8 && members.items.length===0 && booking.member===null && waiting.length===0')

    def test_invalid_availability_is_rejected_and_empty_is_not_an_error(self):
        self.prepare_booking()
        self.js.evaluate("loadSlots(); reply({...slotFixture,datum:'2027-01-13'});")
        self.assertJS("slots.items.length===0 && Boolean(slots.error) && !readySlot()")
        self.js.evaluate('loadSlots(); reply({...slotFixture,verfuegbare_startzeiten:[]});')
        self.assertJS("slots.items.length===0 && slots.error==='' && !slots.loading")

    def test_admin_endpoints_and_payloads_are_actual_contract(self):
        self.boot()
        self.js.evaluate("state.team.items=[{id:9,name:'Testmitarbeiter',aktiv:true,email:null}];")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('service-form',{name:'Neue Leistung',preis:'19.95',dauer_minuten:'25'})});")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')), {'name':'Neue Leistung','preis':'19.95','dauer_minuten':25})
        self.js.evaluate("reply({id:11,name:'Neue Leistung',preis:'19.95',dauer_minuten:25},201);")
        self.js.evaluate("reply([{id:11,name:'Neue Leistung',preis:'19.95',dauer_minuten:25}]);")
        self.assertJS('state.services.items[0].id===11')
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('member-form',{name:'Geändert',email:'',aktiv:'on'},{id:'9'})});")
        self.assertJS("calls.at(-1).url==='/api/mitarbeiter/9' && calls.at(-1).options.method==='PUT'")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')), {'name':'Geändert','email':None,'aktiv':True})
        self.js.evaluate("reply({id:9,name:'Geändert',email:null,aktiv:true});")
        self.js.evaluate("reply([{id:9,name:'Geändert',email:null,aktiv:true}]);")
        self.js.evaluate("while(waiting.length) reply([]);")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('hours-form',{wochentag:'2',startzeit:'08:15',endzeit:'16:45'},{member:'9'})});")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')), {'mitarbeiter_id':9,'wochentag':2,'startzeit':'08:15:00','endzeit':'16:45:00'})
        self.js.evaluate("reply({id:12,mitarbeiter_id:9,wochentag:2,startzeit:'08:15:00',endzeit:'16:45:00'},201);")
        # memberPlan now reloads three real resources; resolve all before the next operation.
        self.js.evaluate('while(waiting.length) reply([]);')
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('absence-form',{start_at:'2027-01-12T09:00',ende_at:'2027-01-13T18:00',grund:'Urlaub'},{member:'9'})});")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')), {'mitarbeiter_id':9,'start_at':'2027-01-12T09:00:00','ende_at':'2027-01-13T18:00:00','grund':'Urlaub'})

    def test_failed_hours_do_not_block_assignments_or_absences(self):
        self.boot()
        self.js.evaluate("state.services.items=serviceFixture; state.services.loaded=true; state.team.items=[{id:9,name:'Testmitarbeiter',aktiv:true}]; memberPlan(9);")
        self.js.evaluate("reply(serviceFixture); reply({detail:'Interner Datenbankfehler'},500); reply([{id:12,mitarbeiter_id:9,start_at:'2027-01-12T09:00:00',ende_at:'2027-01-12T12:00:00',grund:'Urlaub'}]);")
        self.assertJS("ui['#modal'].innerHTML.includes('data-assignment=\"7\"')")
        self.assertJS("ui['#modal'].innerHTML.includes('Arbeitszeiten konnten nicht geladen')")
        self.assertJS("!ui['#modal'].innerHTML.includes('id=\"hours-form\"')")
        self.assertJS("ui['#modal'].innerHTML.includes('Urlaub') && ui['#modal'].innerHTML.includes('absence-form')")

    def test_assignment_deactivation_and_delete_are_server_operations(self):
        self.boot()
        self.js.evaluate("api.assignService(9,7); api.unassignService(9,7); api.deactivateMember(9); api.deleteHours(2); api.deleteAbsence(3); api.deleteService(7);")
        calls=json.loads(self.js.evaluate('JSON.stringify(calls.map(call=>[call.options.method,call.url,call.options.body]))'))
        self.assertEqual(calls[0][:2],['POST','/api/mitarbeiter-services'])
        self.assertEqual(json.loads(calls[0][2]),{'mitarbeiter_id':9,'service_id':7})
        self.assertEqual([entry[:2] for entry in calls[1:]], [
            ['DELETE','/api/mitarbeiter/9/services/7'],['DELETE','/api/mitarbeiter/9'],
            ['DELETE','/api/arbeitszeiten/2'],['DELETE','/api/abwesenheiten/3'],['DELETE','/api/services/7'],
        ])

    def test_appointments_load_and_render_backend_data(self):
        self.boot()
        self.js.evaluate("location.hash='#admin/appointments'; loadResource('appointments');")
        self.assertJS("calls.at(-1).url==='/api/termine'")
        self.assertJS("ui['#app'].innerHTML.includes('Daten werden geladen')")
        self.js.evaluate("reply([{id:101,kunde_id:1,mitarbeiter_id:9,service_id:7,kunde_name:'<img src=x>',service_name:'Beratung',mitarbeiter_name:'Team A',start_at:'2027-01-12T09:15:00',ende_at:'2027-01-12T10:00:00',status:'gebucht',preis_snapshot:'49.00'}]);")
        self.assertJS("ui['#app'].innerHTML.includes('Nr. 101') && ui['#app'].innerHTML.includes('Team A') && ui['#app'].innerHTML.includes('&lt;img src=x&gt;')")
        self.js.evaluate("loadResource('appointments',true); reply({detail:'Fehler'},500);")
        self.assertJS("ui['#app'].innerHTML.includes('role=\"alert\"') && !ui['#app'].innerHTML.includes('Noch keine Termine gebucht')")
        self.js.evaluate("loadResource('appointments',true); reply([]);")
        self.assertJS("ui['#app'].innerHTML.includes('Noch keine Termine gebucht')")

    def test_delete_appointment_confirmation_and_refresh(self):
        self.boot()
        self.js.evaluate("state.appointments.items=[{id:101,kunde_name:'Gast',start_at:'2027-01-12T09:15:00'}]; action({dataset:{action:'delete-appointment',id:'101'}});")
        self.assertJS("calls.length===0 && ui['#modal'].innerHTML.includes('Endgültig löschen') && ui['#modal'].innerHTML.includes('Abbrechen')")
        self.js.evaluate("action({dataset:{action:'confirm-delete-appointment',id:'101'}});")
        self.assertJS("calls.at(-1).url==='/api/termine/101' && calls.at(-1).options.method==='DELETE'")
        self.js.evaluate("reply(null,204);")
        self.assertJS("calls.at(-1).url==='/api/termine' && state.appointments.items.length===0")
        self.js.evaluate("reply([]);")
        self.assertJS("!ui['#modal'].open && state.appointments.loaded")

    def test_connection_overview_only_in_settings(self):
        self.boot()
        self.js.evaluate("location.hash='#admin/overview'; render();")
        self.assertJS("!ui['#app'].innerHTML.includes('connection-label') && !ui['#app'].innerHTML.includes('Verbindungsübersicht')")
        self.assertJS(r"(ui['#app'].innerHTML.match(/href=\"#admin\/settings\"/g)||[]).length===1")
        self.js.evaluate("location.hash='#admin/settings'; render();")
        self.assertJS("ui['#app'].innerHTML.includes('integration-list')")

    def test_screen_rendering_and_html_escaping(self):
        self.boot()
        self.js.evaluate("state.services.items=[{...serviceFixture[0],name:'<img src=x onerror=alert(1)>'}]; state.services.loaded=true; state.team.loaded=true;")
        for view in ['overview','appointments','messages','services','team','settings']:
            self.js.evaluate(f"location.hash='#admin/{view}'; render();")
            self.assertJS("ui['#app'].innerHTML.includes('admin-layout')")
            self.assertJS("!ui['#app'].innerHTML.includes('<img src=x')")
        self.js.evaluate("location.hash='#book'; render();")
        self.assertJS("ui['#app'].innerHTML.includes('&lt;img src=x')")
        self.js.evaluate("location.hash='#admin'; render();")
        self.assertJS("ui['#app'].innerHTML.includes('nicht passwortgeschützt') && !ui['#app'].innerHTML.includes('login-form')")

    def test_berlin_dates_and_calendar_export_unicode_folding(self):
        self.boot()
        self.assertJS("dayKey(new Date('2026-10-30T23:30:00Z'))==='2026-10-31'")
        self.assertJS("addDays('2026-10-31',1)==='2026-11-01'")
        content=self.js.evaluate("calendarFile({...bookingFixture,service_name:'ÄÖÜ äöü – '.repeat(20)})")
        self.assertIn('DTSTART;TZID=Europe/Berlin:20270112T091500',content)
        self.assertTrue(all(len(line.encode('utf-8')) <= 75 for line in content.split('\r\n')))

    def test_guest_creation_then_booking_and_no_identity_lookup(self):
        self.prepare_booking()
        self.js.evaluate("bookingCustomer=null; submitBooking({name:'Neue Person',email:'new@example.com'}); submitBooking({name:'Neue Person',email:'new@example.com'});")
        self.assertJS("waiting[0].url==='/api/kunden' && calls.filter(call=>call.url==='/api/kunden').length===1")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')), {'name':'Neue Person','email':'new@example.com'})
        self.assertJS("!calls.some(call=>call.url.startsWith('/api/kunden?'))")
        self.js.evaluate('reply({id:82},201);')
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body'))['kunde_id'],82)
        self.js.evaluate('reply({...bookingFixture,kunde_id:82},201);')
        self.js.evaluate('reply({...slotFixture,verfuegbare_startzeiten:[]});')
        self.assertJS("completedBooking.customer_name==='Neue Person' && completedBooking.kunde_id===82")
        self.assertJS("!ui['#app'].innerHTML.includes('Kundennummer')")

    def test_failed_contact_creation_never_posts_a_booking(self):
        self.prepare_booking()
        self.js.evaluate("bookingCustomer=null; submitBooking({name:'Neue Person',email:'new@example.com'}); reply({detail:'Interner Datenbankfehler'},500);")
        self.assertJS("!calls.some(call=>call.url==='/api/termine') && !bookingOutcomeUnknown && !pendingMarker()")
        self.assertJS("booking.details.email==='new@example.com' && bookingError.includes('noch keine Terminbuchung')")

    def test_changed_email_never_reuses_previous_contact(self):
        self.prepare_booking()
        self.js.evaluate("submitBooking({name:'Testperson',email:'changed@example.com'});")
        self.assertJS("waiting[0].url==='/api/kunden' && bookingCustomer===null")

    def test_invalid_customer_fields_prevent_writes(self):
        self.prepare_booking()
        self.js.evaluate("let validationError=''; submitBooking({name:' ',email:'invalid'}).catch(error=>validationError=error.message);")
        self.assertJS("validationError.includes('Namen') && !calls.some(call=>call.options.method==='POST')")
        self.js.evaluate("submitBooking({name:'Person',email:'invalid'}).catch(error=>validationError=error.message);")
        self.assertJS("validationError.includes('E-Mail') && !calls.some(call=>call.options.method==='POST')")

    def test_absence_load_failure_disables_unsafe_edit_form(self):
        self.boot()
        self.js.evaluate("state.services.items=serviceFixture; state.services.loaded=true; state.team.items=[{id:9,name:'Person',aktiv:true}]; memberPlan(9);")
        self.js.evaluate("reply([]); reply([]); reply({detail:'Fehler'},500);")
        self.assertJS("!ui['#modal'].innerHTML.includes('id=\"absence-form\"') && ui['#modal'].innerHTML.includes('Abwesenheiten konnten nicht geladen')")
        self.assertJS("ui['#modal'].innerHTML.includes('id=\"hours-form\"')")

    def test_week_boundaries_sunday_monday_year_and_dst(self):
        self.boot()
        self.assertJS("weekMonday('2027-01-03')==='2026-12-28'")
        self.assertJS("weekMonday('2027-01-04')==='2027-01-04'")
        self.assertJS("weekDays('2026-10-19').join(',')==='2026-10-19,2026-10-20,2026-10-21,2026-10-22,2026-10-23,2026-10-24,2026-10-25'")
        self.assertJS("rollCurrentWeek('2026-12-28','2027-01-03','2027-01-04')==='2027-01-04'")
        self.assertJS("rollCurrentWeek('2027-01-11','2027-01-03','2027-01-04')==='2027-01-11'")
        self.js.evaluate("calendarDay='2027-01-03'; homeWeek='2026-12-28'; checkCalendarClock(new Date('2027-01-03T23:01:00Z'));")
        self.assertJS("homeWeek==='2027-01-04' && calendarDay==='2027-01-04'")

    def test_day_change_invalidates_past_booking_and_preserves_contact(self):
        self.prepare_booking()
        self.js.evaluate("bookingCalendarDay='2027-01-12'; booking.details={name:'Testperson',email:'guest@example.com'}; checkCalendarClock(new Date('2027-01-12T23:05:00Z'));")
        self.assertJS("booking.day==='2027-01-13' && booking.step===2 && booking.start===''")
        self.assertJS("booking.details.name==='Testperson' && waiting[0].url.includes('datum=2027-01-13')")

    def test_return_to_tab_rechecks_slot_and_removes_stale_selection(self):
        self.prepare_booking()
        self.js.evaluate("document.visibilityState='visible'; refreshOnReturn();")
        self.assertJS("waiting[0].url.startsWith('/api/verfuegbare-termine?')")
        self.js.evaluate('reply({...slotFixture,verfuegbare_startzeiten:[]});')
        self.assertJS("booking.step===2 && booking.start==='' && bookingError.includes('nicht mehr verfügbar')")

    def setup_fixture(self):
        self.boot()
        self.js.evaluate("""
          state.services.items=serviceFixture; state.services.loaded=true;
          employeeSetup={step:5,name:'Neue Person',email:'',services:[7],hours:[{wochentag:1,startzeit:'09:00:00',endzeit:'17:00:00'}],absences:[{start_at:'2027-01-11T12:00:00',ende_at:'2027-01-11T12:30:00',grund:'Pause'}],id:null,saving:false,completed:false,error:'',halted:false,unknown:false,progress:[]};
        """)

    def test_employee_setup_saves_existing_endpoints_in_order(self):
        self.setup_fixture()
        self.js.evaluate('saveEmployeeSetup(); saveEmployeeSetup();')
        self.assertJS("calls.length===1 && waiting[0].url==='/api/mitarbeiter'")
        self.js.evaluate("reply({id:55,name:'Neue Person',email:null,aktiv:true},201);")
        self.assertJS("waiting[0].url==='/api/mitarbeiter-services'")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')),{'mitarbeiter_id':55,'service_id':7})
        self.js.evaluate('reply({mitarbeiter_id:55,service_id:7},201);')
        self.assertJS("waiting[0].url==='/api/arbeitszeiten'")
        self.js.evaluate('reply({id:56},201);')
        self.assertJS("waiting[0].url==='/api/abwesenheiten'")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body'))['grund'],'Pause')
        self.js.evaluate('reply({id:57},201);')
        self.assertJS("waiting[0].url==='/api/mitarbeiter' && waiting[0].options.method==='GET'")
        self.js.evaluate("reply([{id:55,name:'Neue Person',email:null,aktiv:true}]);")
        self.assertJS('employeeSetup.completed && !employeeSetup.saving && employeeSetup.progress.length===4')
        self.assertJS("ui['#modal'].innerHTML.includes('Alle geplanten Schritte wurden gespeichert')")

    def test_employee_setup_partial_failure_never_repeats_completed_steps(self):
        self.setup_fixture()
        self.js.evaluate('saveEmployeeSetup(); reply({id:55},201);')
        self.js.evaluate("reply({detail:'Zuordnung existiert bereits'},409);")
        self.assertJS("waiting[0].url==='/api/mitarbeiter'")
        self.js.evaluate("reply([{id:55,name:'Neue Person',aktiv:true}]);")
        self.assertJS('employeeSetup.halted && employeeSetup.id===55 && !employeeSetup.unknown && employeeSetup.progress.length===1')
        self.js.evaluate('saveEmployeeSetup();')
        self.assertJS("calls.filter(call=>call.options.method==='POST' && call.url==='/api/mitarbeiter').length===1")
        self.assertJS("!calls.some(call=>call.url==='/api/arbeitszeiten')")

    def test_employee_setup_uncertain_create_blocks_retry(self):
        self.setup_fixture()
        self.js.evaluate('saveEmployeeSetup(); failNetwork();')
        self.js.evaluate('reply([]);')
        self.assertJS('employeeSetup.unknown && employeeSetup.halted && employeeSetup.id===null')
        self.js.evaluate('saveEmployeeSetup();')
        self.assertJS("calls.filter(call=>call.options.method==='POST').length===1")

    def test_setup_requires_service_and_valid_intervals(self):
        self.setup_fixture()
        self.js.evaluate("let setupError=''; employeeSetup.services=[]; saveEmployeeSetup().catch(error=>setupError=error.message);")
        self.assertJS("setupError.includes('Leistung') && calls.length===0")
        self.js.evaluate("employeeSetup.services=[7]; employeeSetup.hours[0].endzeit='08:00:00'; saveEmployeeSetup().catch(error=>setupError=error.message);")
        self.assertJS("setupError.includes('Ende') && calls.length===0")

    def test_employee_setup_defaults_to_entire_week(self):
        self.boot()
        self.js.evaluate("startEmployeeSetup(); reply(serviceFixture);")
        self.assertJS("employeeSetup.hours.length===7 && employeeSetup.hours[6].wochentag===7")
        self.js.evaluate("employeeSetup.step=3; renderEmployeeSetup();")
        self.assertJS("ui['#modal'].innerHTML.includes('data-week-time') && ui['#modal'].innerHTML.includes('unlock-setup-day') && ui['#modal'].innerHTML.includes('readonly')")

    def test_daily_break_save_failure_preserves_form(self):
        self.boot()
        self.js.evaluate("const shared=testForm('team-breaks-form',{'start-0':'12:00','end-0':'12:30'}); handlers.submit({preventDefault(){},target:shared}); reply({detail:'Bitte erneut öffnen'},409);")
        self.assertJS("shared.querySelector('.form-error').textContent.includes('Bitte erneut öffnen') && shared.values['start-0']==='12:00'")

    def test_week_hours_save_all_seven_days(self):
        self.boot()
        self.js.evaluate("const weekForm=testForm('hours-form',{wochentag:'1',startzeit:'09:00',endzeit:'17:00',ganze_woche:'on'},{member:'9'}); handlers.submit({preventDefault(){},target:weekForm});")
        for day in range(1,8):
            self.assertJS(f"JSON.parse(calls.at(-1).options.body).wochentag==={day}")
            self.js.evaluate(f"reply({{id:{day}}},201);")

    def test_week_partial_failure_prevents_duplicate_retry(self):
        self.boot()
        self.js.evaluate("const partial=testForm('hours-form',{wochentag:'1',startzeit:'09:00',endzeit:'17:00',ganze_woche:'on'},{member:'9'}); handlers.submit({preventDefault(){},target:partial}); reply({id:1},201);")
        self.js.evaluate("reply({detail:'Konflikt'},409);")
        self.assertJS("partial.dataset.halted==='true' && partial.querySelector('.form-error').textContent.includes('1 von 7')")

    def test_pencil_replaces_only_selected_day(self):
        self.boot()
        self.js.evaluate("planHours=[{id:12,wochentag:3,startzeit:'09:00:00',endzeit:'17:00:00'}]; action({dataset:{action:'edit-hours',id:'12',member:'9'}});")
        self.assertJS("ui['#modal'].innerHTML.includes('Mittwoch bearbeiten') && ui['#modal'].innerHTML.includes('Änderung speichern')")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('edit-hours-form',{startzeit:'10:00',endzeit:'16:00'},{id:'12',member:'9'})});")
        self.assertJS("calls.at(-1).url==='/api/arbeitszeiten/12' && calls.at(-1).options.method==='DELETE'")
        self.js.evaluate("reply(null,204);")
        self.assertJS("JSON.parse(calls.at(-1).options.body).wochentag===3 && JSON.parse(calls.at(-1).options.body).startzeit==='10:00:00'")

    def test_edit_failure_reports_removed_time(self):
        self.boot()
        self.js.evaluate("hoursEdit={id:12,wochentag:3}; const edit=testForm('edit-hours-form',{startzeit:'10:00',endzeit:'16:00'},{id:'12',member:'9'}); handlers.submit({preventDefault(){},target:edit}); reply(null,204);")
        self.js.evaluate("reply({detail:'Konflikt'},409);")
        self.assertJS("edit.dataset.halted==='true' && edit.querySelector('.form-error').textContent.includes('bisherige Zeit wurde entfernt')")

    def test_daily_breaks_save_once_without_dates_or_member_ids(self):
        self.boot()
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('team-breaks-form',{'start-0':'12:00','end-0':'12:30','start-1':'15:00','end-1':'15:15'})});")
        self.assertJS("calls.length===1 && calls[0].url==='/api/daily-breaks' && calls[0].options.method==='PUT'")
        self.assertEqual(json.loads(self.js.evaluate('calls[0].options.body')),{'breaks':[{'start':'12:00','end':'12:30'},{'start':'15:00','end':'15:15'}],'revision':0})
        self.js.evaluate("reply({breaks:[],revision:1});")

    def test_daily_break_dialog_loads_existing_times_and_allows_empty_save(self):
        self.boot()
        self.js.evaluate("openTeamBreaks(); reply({breaks:[{start:'12:00',end:'12:30'}],revision:3});")
        self.assertJS("ui['#modal'].innerHTML.includes('value=\"12:00\"') && !ui['#modal'].innerHTML.includes('datetime-local') && dailyBreakRevision===3")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('team-breaks-form',{})});")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body')),{'breaks':[],'revision':3})

    def test_shared_break_validation_comes_from_backend(self):
        self.boot()
        self.js.evaluate("state.team.items=[{id:9}]; const breaks=testForm('team-breaks-form',{'start-0':'12:00','end-0':'13:00','start-1':'12:30','end-1':'13:30'}); handlers.submit({preventDefault(){},target:breaks});")
        self.assertJS("calls.length===1 && calls[0].url==='/api/daily-breaks'")
        self.js.evaluate("reply({detail:'Die Pausen dürfen sich nicht überschneiden.'},422);")
        self.assertJS("breaks.querySelector('.form-error').textContent.includes('überschneiden')")

    def test_welcome_name_and_relative_week_labels(self):
        self.boot()
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('welcome-form',{username:'Alex <3'})}); render();")
        self.assertJS("location.hash==='#admin/overview' && ui['#toast'].textContent.includes('Alex <3') && ui['#app'].innerHTML.includes('Alex &lt;3')")
        self.js.evaluate("homeWeek=addDays(weekMonday(calendarDay),7);")
        self.assertJS("homeCalendar().includes('<span class=\"muted\">Folgewoche</span>')")
        self.js.evaluate("homeWeek=addDays(weekMonday(calendarDay),-7);")
        self.assertJS("homeCalendar().includes('<span class=\"muted\">Vorherige Wochen</span>')")

    def test_validation_errors_are_understandable(self):
        self.boot()
        self.js.evaluate("let responseError=''; api.book({}).catch(error=>responseError=error.message); reply({detail:[{loc:['body','kunde_id'],type:'int_parsing',msg:'Input should be a valid integer'}]},422);")
        self.assertJS("responseError.includes('Kontaktdaten') && !responseError.includes('Kundennummer')")

    def test_hours_and_absences_reload_database_state_after_add_and_delete(self):
        self.boot()
        self.js.evaluate("state.team.items=[{id:9,name:'Person',aktiv:true}]; state.services.items=serviceFixture; state.services.loaded=true;")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('hours-form',{wochentag:'2',startzeit:'08:15',endzeit:'16:45'},{member:'9'})}); reply({id:12},201);")
        self.assertJS("waiting.map(item=>item.url).join(',')==='/api/mitarbeiter/9/services,/api/mitarbeiter/9/arbeitszeiten,/api/mitarbeiter/9/abwesenheiten'")
        self.js.evaluate("reply(serviceFixture); reply([{id:12,wochentag:2,startzeit:'08:15:00',endzeit:'16:45:00'}]); reply([]);")
        self.assertJS("ui['#modal'].innerHTML.includes('08:15 – 16:45')")
        self.js.evaluate("action({dataset:{action:'confirm-delete-hours',id:'12',member:'9'}}); reply(null,204);")
        self.js.evaluate("reply(serviceFixture); reply([]); reply([]);")
        self.assertJS("ui['#modal'].innerHTML.includes('Noch keine Arbeitszeiten') && !ui['#modal'].innerHTML.includes('08:15 – 16:45')")
        self.js.evaluate("handlers.submit({preventDefault(){},target:testForm('absence-form',{art:'Pause',start_at:'2027-01-12T12:00',ende_at:'2027-01-12T12:30',grund:'Mittag'},{member:'9'})});")
        self.assertEqual(json.loads(self.js.evaluate('calls.at(-1).options.body'))['grund'], 'Pause: Mittag')
        self.js.evaluate("reply({id:13},201);")
        self.js.evaluate("reply(serviceFixture); reply([]); reply([{id:13,start_at:'2027-01-12T12:00:00',ende_at:'2027-01-12T12:30:00',grund:'Pause: Mittag'}]);")
        self.assertJS("ui['#modal'].innerHTML.includes('Pause: Mittag')")
        self.js.evaluate("action({dataset:{action:'confirm-delete-absence',id:'13',member:'9'}}); reply(null,204);")
        self.js.evaluate("reply(serviceFixture); reply([]); reply([]);")
        self.assertJS("ui['#modal'].innerHTML.includes('Keine Abwesenheiten') && !ui['#modal'].innerHTML.includes('Pause: Mittag')")

    def test_invalid_hours_and_overlap_are_not_reported_as_saved(self):
        self.boot()
        self.js.evaluate("const invalidHours=testForm('hours-form',{wochentag:'2',startzeit:'16:45',endzeit:'08:15'},{member:'9'}); handlers.submit({preventDefault(){},target:invalidHours});")
        self.assertJS("calls.length===0 && invalidHours.querySelector('.form-error').textContent.includes('Ende')")
        self.js.evaluate("invalidHours.values.startzeit='08:00'; invalidHours.values.endzeit='17:00'; handlers.submit({preventDefault(){},target:invalidHours}); reply({detail:'Die Arbeitszeit überschneidet sich mit einer vorhandenen Arbeitszeit'},409);")
        self.assertJS("invalidHours.querySelector('.form-error').textContent.includes('überschneidet') && ui['#toast'].textContent!== 'Änderung gespeichert.' && waiting.length===0")

    def test_no_service_assignment_disables_booking_without_fake_slots(self):
        self.boot()
        self.js.evaluate("booking.service=7; booking.step=2; location.hash='#book'; loadMembers(); reply([]);")
        self.assertJS("booking.member===null && !readySlot() && waiting.length===0 && slots.items.length===0")
        self.assertJS("ui['#app'].innerHTML.includes('keine Ansprechperson verfügbar')")

    def test_setup_preserves_pause_draft_and_rejects_overlapping_entries(self):
        self.setup_fixture()
        self.js.evaluate("employeeSetup.step=4; captureSetupStep({art:'Abwesenheit',start_at:'2027-01-13T12:00',ende_at:'2027-01-13T13:00',grund:'Termin'},false); renderEmployeeSetup();")
        self.assertJS("ui['#modal'].innerHTML.includes('value=\"2027-01-13T12:00\"') && ui['#modal'].innerHTML.includes('value=\"Termin\"')")
        self.js.evaluate("captureSetupAbsence(employeeSetup.absenceDraft);")
        self.assertJS("employeeSetup.absences.length===2 && Object.keys(employeeSetup.absenceDraft).length===0")
        self.js.evaluate("let overlapMessage=''; try {captureSetupAbsence({art:'Pause',start_at:'2027-01-13T12:30',ende_at:'2027-01-13T13:30',grund:''});} catch(error) {overlapMessage=error.message;}")
        self.assertJS("overlapMessage.includes('überschneidet') && employeeSetup.absences.length===2 && calls.length===0")


class SourceContractTests(unittest.TestCase):
    def test_proxy_covers_each_existing_fastapi_path(self):
        import ast
        source=ast.parse((ROOT.parent/'backend'/'main.py').read_text())
        paths=[]
        for item in ast.walk(source):
            if not isinstance(item,ast.FunctionDef): continue
            for decorator in item.decorator_list:
                if isinstance(decorator,ast.Call) and isinstance(decorator.func,ast.Attribute) and isinstance(decorator.func.value,ast.Name) and decorator.func.value.id=='app':
                    paths.append(decorator.args[0].value)
        self.assertGreaterEqual(len(paths),20)
        for path in paths:
            concrete=re.sub(r'\{[^}]+\}','1',path)
            with self.subTest(path=path):
                self.assertIsNotNone(serve.API_ROUTES.fullmatch(concrete))

    def test_booking_model_has_only_the_fields_we_send(self):
        import ast
        source=ast.parse((ROOT.parent/'backend'/'main.py').read_text())
        model=next(node for node in source.body if isinstance(node,ast.ClassDef) and node.name=='TerminErstellen')
        fields={item.target.id for item in model.body if isinstance(item,ast.AnnAssign)}
        self.assertEqual(fields,{'kunde_id','mitarbeiter_id','service_id','start_at'})


if __name__ == '__main__':
    unittest.main()
