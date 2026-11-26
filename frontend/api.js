/** The existing FastAPI contract. All requests use the same-origin /api proxy. */
export class ApiError extends Error {
  constructor(message, status = 0, { aborted = false } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.aborted = aborted;
  }
}

const fieldNames = {
  name: 'Name', preis: 'Preis', dauer_minuten: 'Dauer', email: 'E-Mail-Adresse',
  kunde_id: 'Kontaktdaten', mitarbeiter_id: 'Mitarbeiter', service_id: 'Leistung',
  start_at: 'Beginn', ende_at: 'Ende', startzeit: 'Beginn', endzeit: 'Ende',
  wochentag: 'Wochentag', grund: 'Grund', datum: 'Datum',
};
function errorMessage(detail, status) {
  if (Array.isArray(detail)) {
    return detail.map(issue => {
      const field = issue.loc?.at(-1);
      if (field === 'kunde_id') return 'Die Kontaktdaten konnten nicht zugeordnet werden. Bitte starte den Buchungsversuch erneut.';
      const messages = {
        missing: 'Bitte ausfüllen.', int_parsing: 'Bitte eine ganze Zahl eingeben.',
        greater_than: `Der Wert muss größer als ${issue.ctx?.gt ?? 0} sein.`,
        string_too_short: 'Die Eingabe ist zu kurz.', string_too_long: 'Die Eingabe ist zu lang.',
        less_than_equal: `Der Wert darf höchstens ${issue.ctx?.le} betragen.`,
        greater_than_equal: `Der Wert muss mindestens ${issue.ctx?.ge} betragen.`,
      };
      const message = messages[issue.type] || (field === 'email' ? 'Bitte eine gültige E-Mail-Adresse eingeben.' : 'Bitte die Eingabe prüfen.');
      return `${fieldNames[field] || 'Eingabe'}: ${message}`;
    }).join(' ');
  }
  if (status >= 500) return 'Die Anfrage konnte nicht zuverlässig abgeschlossen werden. Bitte prüfe die Verbindung und den Serverstatus.';
  const translated = {
    'not found': 'Die ausgewählte Leistung ist nicht mehr verfügbar.',
    'Nicht zugeordnet': 'Diese Person ist der Leistung nicht mehr zugeordnet. Bitte wähle erneut.',
    'Kunde existiert nicht': 'Die Kontaktdaten dieses Buchungsversuchs sind nicht mehr verfügbar. Bitte sende deine Angaben erneut.',
    'Datenbankkonflikt': 'Die Änderung ist mit vorhandenen Daten nicht vereinbar. Prüfe Zuordnungen und bereits verwendete E-Mail-Adressen.',
  };
  if (typeof detail === 'string' && detail.trim()) return translated[detail] || detail;
  return status === 404 ? 'Der angeforderte Eintrag wurde nicht gefunden.' : `Die Anfrage ist fehlgeschlagen (HTTP ${status}). Bitte versuche es erneut.`;
}

export async function request(path, { method = 'GET', body, signal } = {}) {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) controller.abort();
  signal?.addEventListener('abort', abort, { once: true });
  const timeout = setTimeout(abort, 12000);
  try {
    const response = await fetch(`/api${path}`, {
      method, signal: controller.signal, cache: 'no-store',
      headers: { Accept: 'application/json', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (response.status === 204 && response.ok) return null;
    const result = await response.json().catch(() => null);
    if (!response.ok) throw new ApiError(errorMessage(result?.detail, response.status), response.status);
    if (result === null) throw new ApiError('Der Server hat keine lesbare Antwort geliefert.', response.status);
    return result;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    const aborted = Boolean(signal?.aborted);
    throw new ApiError(aborted ? 'Anfrage abgebrochen.' : error.name === 'AbortError'
      ? 'Die Anfrage hat zu lange gedauert. Bitte prüfe die Verbindung.'
      : 'Die Verbindung zum Server wurde unterbrochen. Bitte prüfe, ob das Backend erreichbar ist.', 0, { aborted });
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener('abort', abort);
  }
}

export function expectList(result) {
  if (!Array.isArray(result) || result.some(item => !item || !Number.isSafeInteger(item.id) || item.id <= 0)) {
    throw new ApiError('Die Serverantwort hat ein unerwartetes Format. Bitte aktualisiere die Ansicht.');
  }
  return result;
}
const list = async (path, options) => expectList(await request(path, options));
export const api = {
  dailyBreaks: () => request('/daily-breaks'),
  saveDailyBreaks: payload => request('/daily-breaks', {method:'PUT',body:payload}),
  appointments: () => list('/termine'),
  deleteAppointment: id => request(`/termine/${id}`, { method: 'DELETE' }),
  services: () => list('/services'),
  service: id => request(`/services/${id}`),
  serviceMembers: (id, signal) => list(`/services/${id}/mitarbeiter`, { signal }),
  availability: ({ service, member, day }, signal) => request(`/verfuegbare-termine?mitarbeiter_id=${encodeURIComponent(member)}&service_id=${encodeURIComponent(service)}&datum=${encodeURIComponent(day)}`, { signal }),
  createCustomer: payload => request('/kunden', { method: 'POST', body: payload }),
  book: payload => request('/termine', { method: 'POST', body: payload }),
  saveService: (payload, id) => request(`/services${id ? `/${id}` : ''}`, { method: id ? 'PUT' : 'POST', body: payload }),
  deleteService: id => request(`/services/${id}`, { method: 'DELETE' }),
  team: () => list('/mitarbeiter'),
  member: id => request(`/mitarbeiter/${id}`),
  saveMember: (payload, id) => request(`/mitarbeiter${id ? `/${id}` : ''}`, { method: id ? 'PUT' : 'POST', body: payload }),
  deactivateMember: id => request(`/mitarbeiter/${id}`, { method: 'DELETE' }),
  memberServices: id => list(`/mitarbeiter/${id}/services`),
  assignService: (member, service) => request('/mitarbeiter-services', { method: 'POST', body: { mitarbeiter_id: member, service_id: service } }),
  unassignService: (member, service) => request(`/mitarbeiter/${member}/services/${service}`, { method: 'DELETE' }),
  hours: id => list(`/mitarbeiter/${id}/arbeitszeiten`),
  saveHours: payload => request('/arbeitszeiten', { method: 'POST', body: payload }),
  deleteHours: id => request(`/arbeitszeiten/${id}`, { method: 'DELETE' }),
  absences: id => list(`/mitarbeiter/${id}/abwesenheiten`),
  saveAbsence: payload => request('/abwesenheiten', { method: 'POST', body: payload }),
  deleteAbsence: id => request(`/abwesenheiten/${id}`, { method: 'DELETE' }),
};
