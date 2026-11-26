export const dayKey = (date = new Date()) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Berlin', year: 'numeric', month: '2-digit', day: '2-digit' }).format(date);
export const dateAt = (day, time = '12:00') => new Date(`${day}T${time}:00`);
export function addDays(day, count) { const d = dateAt(day); d.setDate(d.getDate() + count); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }

// Presentation and wire-format validation only. Availability is calculated by FastAPI.
export const localDateTime = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?$/;
export const clockLabel = value => String(value).slice(11, 16);
export const slotKey = ({ service, member, day }) => `${service}/${member}/${day}`;
export const positiveId = value => Number.isSafeInteger(Number(value)) && Number(value) > 0;
export const withSeconds = value => value.length === 5 || value.length === 16 ? `${value}:00` : value;

export function availabilityFromResponse(result, selection) {
  if (!result || result.service_id !== selection.service || result.mitarbeiter_id !== selection.member || result.datum !== selection.day ||
      !Number.isInteger(result.dauer_minuten) || result.dauer_minuten <= 0 || !Array.isArray(result.verfuegbare_startzeiten) ||
      result.verfuegbare_startzeiten.some(start => typeof start !== 'string' || !localDateTime.test(start) || start.slice(0, 10) !== selection.day)) {
    throw new Error('Die verfügbaren Zeiten konnten nicht eindeutig zugeordnet werden. Bitte lade sie erneut.');
  }
  // Preserve each supplied timestamp exactly. No locally generated or filtered slots.
  return result.verfuegbare_startzeiten;
}
export function bookingPayload(selection, customerId) {
  if (!positiveId(customerId)) throw new Error('Die Kontaktdaten konnten nicht eindeutig zugeordnet werden. Bitte starte den Buchungsversuch erneut.');
  if (!positiveId(selection.member) || !positiveId(selection.service) || !localDateTime.test(selection.start || '')) {
    throw new Error('Bitte wähle Leistung, Ansprechperson und Startzeit erneut aus.');
  }
  return { kunde_id: Number(customerId), mitarbeiter_id: selection.member, service_id: selection.service, start_at: selection.start };
}
export function confirmationFromResponse(result, payload) {
  if (!result || !positiveId(result.termin_id) || result.kunde_id !== payload.kunde_id || result.mitarbeiter_id !== payload.mitarbeiter_id ||
      result.service_id !== payload.service_id || result.start_at !== payload.start_at || !localDateTime.test(result.ende_at || '') ||
      result.ende_at <= result.start_at || result.status !== 'gebucht') {
    throw new Error('Die Buchungsantwort konnte nicht eindeutig bestätigt werden. Bitte lass den Buchungsstatus prüfen, bevor du erneut buchst.');
  }
  return result;
}
export function calendarFile(record) {
  const escape = value => String(value).replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;');
  const compact = value => value.replace(/[-:]/g, '').replace(/\.\d+$/, '');
  const lines = [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//envion//Booking//DE', 'CALSCALE:GREGORIAN',
    'BEGIN:VTIMEZONE', 'TZID:Europe/Berlin', 'BEGIN:DAYLIGHT', 'DTSTART:19700329T020000',
    'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU', 'TZOFFSETFROM:+0100', 'TZOFFSETTO:+0200', 'TZNAME:CEST', 'END:DAYLIGHT',
    'BEGIN:STANDARD', 'DTSTART:19701025T030000', 'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU',
    'TZOFFSETFROM:+0200', 'TZOFFSETTO:+0100', 'TZNAME:CET', 'END:STANDARD', 'END:VTIMEZONE',
    'BEGIN:VEVENT', `UID:envion-${record.termin_id}@booking.local`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '')}`,
    `DTSTART;TZID=Europe/Berlin:${compact(record.start_at)}`, `DTEND;TZID=Europe/Berlin:${compact(record.ende_at)}`,
    `SUMMARY:${escape(record.service_name)}`, `DESCRIPTION:Buchungsnummer ${record.termin_id}. Status: gebucht.`,
    'END:VEVENT', 'END:VCALENDAR',
  ];
  // RFC 5545: fold at 75 UTF-8 octets, keeping complete Unicode characters.
  return lines.map(line => {
    let result = '', bytes = 0;
    for (const char of line) {
      const size = new TextEncoder().encode(char).length;
      if (bytes + size > 75) { result += '\r\n '; bytes = 1; }
      result += char; bytes += size;
    }
    return result;
  }).join('\r\n') + '\r\n';
}

export function customerPayload(details) {
  const name = String(details.name || '').trim();
  const email = String(details.email || '').trim();
  if (!name || name.length > 100) throw new Error('Bitte gib deinen Namen mit höchstens 100 Zeichen ein.');
  if (email.length > 150 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new Error('Bitte gib eine gültige E-Mail-Adresse ein.');
  return {name, email};
}
export function weekMonday(day = dayKey()) {
  return addDays(day, -((dateAt(day).getDay() + 6) % 7));
}
export const weekDays = monday => Array.from({length:7}, (_, index) => addDays(monday, index));
export function rollCurrentWeek(displayedWeek, oldDay, newDay) {
  return displayedWeek === weekMonday(oldDay) ? weekMonday(newDay) : displayedWeek;
}

export function validateSetup(draft) {
  if (!String(draft.name || '').trim()) throw new Error('Bitte gib einen Namen ein.');
  if (!draft.services.length) throw new Error('Wähle mindestens eine Leistung aus.');
  if (!draft.hours.length) throw new Error('Lege mindestens einen Arbeitstag fest.');
  for (const entry of draft.hours) {
    if (!entry.startzeit || !entry.endzeit || entry.startzeit >= entry.endzeit) throw new Error('An jedem Arbeitstag muss das Ende nach dem Beginn liegen.');
  }
  for (const entry of draft.absences) {
    if (!entry.start_at || !entry.ende_at || entry.start_at >= entry.ende_at) throw new Error('Bei Pausen und Abwesenheiten muss das Ende nach dem Beginn liegen.');
  }
}
