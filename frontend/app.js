import { api, ApiError } from './api.js';
import { dayKey, dateAt, addDays, clockLabel, slotKey, positiveId, withSeconds, availabilityFromResponse, bookingPayload, confirmationFromResponse, calendarFile, customerPayload, weekMonday, weekDays, rollCurrentWeek, validateSetup } from './domain.js';

const $ = (selector, root = document) => root.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>"']/g, x => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[x]));
const money = value => new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(Number(value));
const dateLabel = (day, options = {}) => dateAt(day).toLocaleDateString('de-DE', { day: 'numeric', month: 'long', ...options });
const initials = name => String(name || '').split(' ').map(part => part[0]).slice(0, 2).join('');
const paths = {
  leaf: '<path d="M5 14C5 6 11 3 21 3c0 10-4 16-12 16M4 21 17 8"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M16 3v4M8 3v4M3 11h18m-13 5h2m4 0h2"/>',
  message: '<path d="M21 11a8 8 0 0 1-8 8H7l-4 3V5a2 2 0 0 1 2-2h8a8 8 0 0 1 8 8Z"/><path d="M8 8h8m-8 5h5"/>',
  layers: '<path d="m12 3 10 5-10 5L2 8l10-5Zm-10 9 10 5 10-5M2 16l10 5 10-5"/>',
  team: '<circle cx="9" cy="8" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3m2-16a3 3 0 0 1 0 6m1 3a5 5 0 0 1 3 5v2"/>',
  settings: '<path d="M4 7h16M4 17h16"/><circle cx="8" cy="7" r="3"/><circle cx="16" cy="17" r="3"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  chevron: '<path d="m9 5 7 7-7 7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  search: '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
  external: '<path d="M14 3h7v7m-9 2 9-9M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5"/>',
  logout: '<path d="M10 3H5v18h5m4-14 5 5-5 5m-5-5h10"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m3 6 9 7 9-7"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 4v3"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  trash: '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
  edit: '<path d="m15 4 5 5M4 20l5-1L21 7l-5-5L4 14v6Z"/>',
  spark: '<path d="m12 3 3 6 6 3-6 3-3 6-3-6-6-3 6-3 3-6Z"/>',
};
const icon = (name, cls = '') => `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] || paths.calendar}</svg>`;
const brand = () => `<a class="brand" href="#home" aria-label="envion Startseite"><span class="brand-symbol">${icon('leaf')}</span>envion<span class="brand-dot">.</span></a>`;
const avatar = (name, i = 0) => `<span class="avatar tone-${i % 4}">${esc(initials(name))}</span>`;
const empty = (title, description, type = 'calendar') => `<div class="empty">${icon(type)}<h3>${title}</h3><p>${description}</p></div>`;
const state = {
  appointments: { items: [], loaded: false, loading: false, error: '' },
  services: { items: [], loaded: false, loading: false, error: '' },
  team: { items: [], loaded: false, loading: false, error: '' },
};
const data = () => ({ services: state.services.items, team: state.team.items });
const getService = id => state.services.items.find(item => item.id === id);
const getMember = id => state.team.items.find(item => item.id === id);
let view = 'overview';
const freshBooking = () => ({ step: 1, service: null, member: null, day: dayKey(), weekStart: weekMonday(), start: '', details: {}, needsReload: false });
let booking = freshBooking();
let members = { items: [], loading: false, error: '', service: null };
let slots = { items: [], loading: false, error: '', key: '', duration: null };
let bookingCustomer = null;
let completedBooking = null, bookingError = '', submitting = false;
let membersSequence = 0, slotsSequence = 0, membersController, slotsController;
let assignmentBusy = false;
let planHours = [], hoursEdit = null, welcomeName = "";
let dailyBreakRevision = 0, nextBreakIndex = 0;
let planMember = null, modalRevision = 0, toastTimer;
const pendingKey = 'envion.booking.pending';
function pendingMarker(value) {
  try { if (value === undefined) return sessionStorage.getItem(pendingKey) === '1'; sessionStorage.setItem(pendingKey, value ? '1' : ''); }
  catch { /* The in-memory submission guard still works when storage is unavailable. */ }
  return false;
}
let bookingOutcomeUnknown = pendingMarker();
const selectedMember = () => members.items.find(item => item.id === booking.member);
const readySlot = () => !members.loading && !members.error && !slots.loading && !slots.error && slots.key === slotKey(booking) && slots.items.includes(booking.start);

function toast(message) {
  const element = $('#toast');
  element.textContent = message;
  element.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove('visible'), 6500);
}
function openModal(html) {
  modalRevision++;
  const modal = $('#modal');
  modal.innerHTML = `<button class="icon-button modal-close" data-action="close-modal" aria-label="Schließen">${icon('close')}</button>${html}`;
  if (!modal.open) modal.showModal();
  return modalRevision;
}
function closeModal() { if (employeeSetup?.saving) return; modalRevision++; $('#modal').close(); }
function modalError(error) {
  let element = $('#modal .form-error');
  if (!element) { element = document.createElement('p'); element.className = 'form-error'; element.setAttribute('role', 'alert'); $('#modal').append(element); }
  element.textContent = error.message;
}
const errorBanner = (message, action = 'reload') => `<div class="error-banner" role="alert">${esc(message)} <button class="text-button" data-action="${action}">Erneut versuchen</button></div>`;
const loadingMessage = message => `<p class="loading-line" role="status">${message}</p>`;
function listState(key, emptyTitle, emptyDescription) {
  const resource = state[key];
  if (resource.loading) return loadingMessage('Daten werden geladen …');
  if (resource.error) return errorBanner(resource.error);
  if (!resource.items.length) return empty(emptyTitle, emptyDescription, key === 'team' ? 'team' : 'layers');
  return '';
}
async function loadResource(key, force = false) {
  const resource = state[key];
  if (resource.loading) {
    await resource.pending;
    if (force) return loadResource(key,true);
    return;
  }
  if (resource.loaded && !force) return;
  resource.loading = true; resource.error = ''; render();
  resource.pending = (async () => {
    try { resource.items = await api[key](); resource.loaded = true; }
    catch(error) { resource.items = []; resource.loaded = false; resource.error = error.message; }
    finally { resource.loading = false; render(); }
  })();
  await resource.pending;
}
async function loadCatalog(force = false) {
  const tasks = [loadResource('services', force)];
  if (location.hash.startsWith('#admin/')) tasks.push(loadResource('team', force), loadResource('appointments', true));
  await Promise.all(tasks);
}
function clearSlots() {
  slotsSequence++; slotsController?.abort();
  slots = { items: [], loading: false, error: '', key: '', duration: null };
  booking.start = '';
}
function invalidateBooking() {
  membersSequence++; membersController?.abort(); clearSlots();
  members = { items: [], loading: false, error: '', service: null };
  booking.member = null; booking.needsReload = true;
}
async function loadMembers() {
  const sequence = ++membersSequence;
  membersController?.abort(); membersController = new AbortController();
  const service = booking.service, previousMember = booking.member;
  clearSlots(); booking.member = null; booking.needsReload = false;
  members = { items: [], loading: true, error: '', service };
  render();
  try {
    const result = await api.serviceMembers(service, membersController.signal);
    if (sequence !== membersSequence || service !== booking.service) return;
    members = { items: result, loading: false, error: '', service };
    booking.member = result.some(item => item.id === previousMember) ? previousMember : result[0]?.id ?? null;
    render();
    if (booking.member) await loadSlots();
  } catch (error) {
    if (sequence !== membersSequence || error.aborted) return;
    members = { items: [], loading: false, error: error.message, service };
    render();
  }
}
async function loadSlots({ keepSelection = false, quiet = false } = {}) {
  const sequence = ++slotsSequence;
  slotsController?.abort(); slotsController = new AbortController();
  const selection = { service: booking.service, member: booking.member, day: booking.day };
  const key = slotKey(selection), previousStart = keepSelection ? booking.start : '';
  booking.start = '';
  if (!selection.service || !selection.member) { slots = { items: [], loading: false, error: '', key, duration: null }; return; }
  slots = { items: [], loading: true, error: '', key, duration: null };
  if (!quiet) render();
  try {
    const response = await api.availability(selection, slotsController.signal);
    if (sequence !== slotsSequence || key !== slotKey(booking)) return;
    slots = { items: availabilityFromResponse(response, selection), loading: false, error: '', key, duration: response.dauer_minuten };
    booking.start = slots.items.includes(previousStart) ? previousStart : '';
    if (previousStart && !booking.start && booking.step === 3 && !completedBooking) {
      captureBookingDraft(); booking.step = 2; bookingError = 'Diese Startzeit ist inzwischen nicht mehr verfügbar. Bitte wähle eine neue Zeit.';
    }
  } catch (error) {
    if (sequence !== slotsSequence || error.aborted) return;
    slots = { items: [], loading: false, error: error.message, key, duration: null };
  }
  if (sequence === slotsSequence) render();
}
const header = (active = '') => `<header class="public-header"><div class="public-nav">${brand()}<nav aria-label="Hauptnavigation"><a class="${active === 'home' ? 'active' : ''}" href="#home">Startseite</a><a href="#book">Termin buchen</a><button class="nav-link" data-action="contact">Kontakt</button></nav><a class="btn btn-subtle" href="#admin">Arbeitsbereich ${icon('arrow')}</a></div></header>`;
const footer = () => `<footer class="public-footer"><div>${brand()}<span>Mehr Zeit für das Wesentliche.</span></div><div><button class="text-button" data-action="privacy">Hinweise zur Buchung</button><span>© ${new Date().getFullYear()} envion</span></div></footer>`;
let calendarDay = dayKey();
let bookingCalendarDay = calendarDay;
let homeWeek = weekMonday(calendarDay);
let calendarTimer;
function homeCalendar() {
  const days = weekDays(homeWeek);
  return `<div class="preview-calendar" id="home-calendar"><div class="preview-top"><span class="mini-logo">${icon('leaf')} envion</span><span class="muted">${homeWeek > weekMonday(calendarDay) ? 'Folgewoche' : homeWeek < weekMonday(calendarDay) ? 'Vorherige Wochen' : 'Deine Woche'}</span></div><div class="preview-heading"><div><span class="eyebrow">MONTAG BIS SONNTAG</span><h3>${dateLabel(days[0],{month:'short'})} – ${dateLabel(days[6],{month:'short',year:'numeric'})}</h3></div><div class="calendar-controls"><button class="icon-button" data-action="home-week" data-value="-7" aria-label="Vorherige Kalenderwoche">‹</button><button class="icon-button" data-action="home-week" data-value="7" aria-label="Nächste Kalenderwoche">›</button></div></div><div class="mini-week">${days.map(day => `<div class="${day === calendarDay ? 'picked' : ''}" ${day === calendarDay ? 'aria-current="date"' : ''}><small>${dateAt(day).toLocaleDateString('de-DE',{weekday:'short'})}</small><strong>${dateAt(day).getDate()}</strong><i></i></div>`).join('')}</div><div class="preview-week-note"><span>Ein guter Plan beginnt mit deiner Zeit.</span><button class="text-button" data-action="home-week" data-value="7">Folgewoche</button><button class="text-button" data-action="home-week" data-value="-7">Vorherige Wochen</button></div><div class="preview-bottom">${icon('calendar')} Freie Uhrzeiten findest du in der Terminbuchung.</div></div>`;
}
function updateHomeCalendar() {
  const element = $('#home-calendar');
  if (element) element.outerHTML = homeCalendar();
}
function checkCalendarClock(now = new Date()) {
  const today = dayKey(now);
  if (today !== calendarDay) {
    homeWeek = rollCurrentWeek(homeWeek,calendarDay,today);
    calendarDay = today;
    updateHomeCalendar();
  }
  if (today !== bookingCalendarDay && !submitting) {
    booking.weekStart = rollCurrentWeek(booking.weekStart || weekMonday(booking.day),bookingCalendarDay,today);
    bookingCalendarDay = today;
    if (!completedBooking && booking.day < today) {
      captureBookingDraft();
      booking.day = today; booking.weekStart = weekMonday(today);
      clearSlots();
      if (booking.step > 1) booking.step = 2;
      bookingError = 'Ein neuer Tag hat begonnen. Bitte wähle eine aktuelle Startzeit.';
      if (location.hash.startsWith('#book')) {
        render();
        if (booking.member) loadSlots();
      }
    } else if (location.hash.startsWith('#book') && !completedBooking) render();
  }
}
function scheduleCalendarCheck() {
  clearTimeout(calendarTimer);
  calendarTimer = setTimeout(() => { checkCalendarClock(); scheduleCalendarCheck(); },60000);
}
function refreshOnReturn() {
  if (document.visibilityState === 'hidden') return;
  checkCalendarClock();
  if (location.hash.startsWith('#book') && booking.step > 1 && booking.member && !submitting && !completedBooking && !slots.loading && !members.loading) {
    loadSlots({keepSelection:true});
  }
}

function homePage() {
  return `${header('home')}<main id="main"><section class="hero wrap"><div class="hero-copy"><span class="eyebrow"><span class="tiny-dot"></span> GUTE PLANUNG. GUTES GEFÜHL.</span><h1>Deine Zeit.<br>In guten <span class="serif">Händen.</span></h1><p>Weniger organisieren. Mehr möglich machen.<br>Buche deinen nächsten Termin ganz entspannt –<br class="desktop-only"> wann und wo es für dich passt.</p><div class="hero-actions"><a class="btn btn-primary btn-lg" href="#book">Wunschtermin finden ${icon('arrow')}</a><a class="text-link" href="#how">So funktioniert’s <span>↗</span></a></div><div class="hero-proof"><div class="stacked-avatars"><span class="avatar tone-0">${icon('team')}</span><span class="avatar tone-1">${icon('calendar')}</span><span class="avatar tone-2">${icon('check')}</span></div><div><strong>Persönlich für dich da.</strong><span>Einfach buchen. Entspannt ankommen.</span></div></div></div><div class="hero-art" aria-label="Vorschau der Terminplanung"><span class="orb orb-one"></span><span class="orb orb-two"></span><div class="floating-note note-top">${icon('spark')} Ein guter Tag beginnt mit einem Plan.</div>${homeCalendar()}<div class="floating-note note-bottom"><span class="success-icon">${icon('check')}</span><div><strong>Weniger Alltag. Mehr Freiraum.</strong><small>Dein Termin ist nur ein paar Klicks entfernt.</small></div></div><div class="art-caption">MADE FOR YOUR EVERYDAY.</div></div></section><section class="value-strip wrap"><span>${icon('clock')} Rund um die Uhr buchen</span><span>${icon('check')} In wenigen Schritten erledigt</span><span>${icon('team')} Persönlicher Kontakt</span><span>${icon('calendar')} Dein Wunschtermin im Blick</span></section><section class="how-section wrap" id="how"><div class="section-heading"><div><span class="eyebrow">WENIGER AUFWAND. MEHR VORFREUDE.</span><h2>Ein guter Termin beginnt <span class="serif">ganz einfach.</span></h2></div><p>Drei kleine Schritte.<br>Und der Rest deines Tages gehört dir.</p></div><div class="steps-cards">${[['01', 'Das Richtige finden', 'Wähle die Leistung, die zu dir passt. Dauer und Preis siehst du auf einen Blick.', 'layers'], ['02', 'Deinen Moment wählen', 'Such dir deine Ansprechperson und eine passende Zeit im Kalender aus.', 'calendar'], ['03', 'Entspannt zurücklehnen', 'Ergänze deinen Namen und deine E-Mail-Adresse und prüfe deine Buchung.', 'sun']].map(([n, t, p, i]) => `<article><div><span class="step-number">${n}</span>${icon(i)}</div><h3>${t}</h3><p>${p}</p></article>`).join('')}</div></section><section class="bottom-cta wrap"><div><span class="eyebrow">WIR FREUEN UNS AUF DICH.</span><h2>Platz für deinen <span class="serif">nächsten Schritt.</span></h2></div><a class="btn btn-primary btn-lg" href="#book">Termin auswählen ${icon('arrow')}</a></section><div class="demo-footnote wrap">envion booking · Zeit für deinen nächsten Termin</div></main>${footer()}`;
}
function workspaceEntry() {
  return `${header()}<main id="main" class="login-layout wrap"><section class="login-story"><span class="eyebrow">DEIN ALLTAG. ETWAS LEICHTER.</span><h1>Alles im Blick.<br>Mehr im <span class="serif">Moment.</span></h1><p>Dein Raum für Leistungen, dein Team und all die kleinen Dinge, die ein Unternehmen bewegen.</p><div class="login-illustration"><div class="login-orbit"></div><span class="orbit-icon orbit-a">${icon('calendar')}</span><span class="orbit-icon orbit-b">${icon('message')}</span><span class="orbit-icon orbit-c">${icon('team')}</span><span class="orbit-center">${icon('leaf')}</span></div></section><section class="login-card"><span class="small-icon">${icon('layers')}</span><h2>Dein Arbeitsbereich.</h2><p>Verwalte Leistungen, Mitarbeitende und verfügbare Zeiten direkt in deinem System.</p><div class="info-box"><strong>Lokaler Verwaltungszugang</strong><p>Eine Benutzeranmeldung ist noch nicht verfügbar. Dieser Zugang ist nicht passwortgeschützt.</p></div><form id="welcome-form"><label>Dein Nutzername<input name="username" autocomplete="nickname" maxlength="100" required></label><p class="form-error" role="alert"></p><button type="submit" class="btn btn-primary full">Arbeitsbereich öffnen ${icon('arrow')}</button></form><p class="fine-print">Änderungen werden in deiner Datenbank gespeichert. Der lokale Zugang ersetzt keine Anmeldung für einen öffentlichen Betrieb.</p></section></main>${footer()}`;
}
const navigation = [['overview','grid','Übersicht'],['appointments','calendar','Termine'],['messages','message','Nachrichten'],['services','layers','Leistungen'],['team','team','Team & Zeiten']];
function adminPage() {
  const title = [...navigation, ['settings','settings','Einstellungen']].find(item => item[0] === view)?.[2] || 'Übersicht';
  return `<div class="admin-layout"><aside class="sidebar" id="sidebar">${brand()}<div class="workspace-card"><span class="workspace-icon">e.</span><div><strong>Mein Unternehmen</strong><small>envion booking</small></div></div><span class="nav-caption">ARBEITSBEREICH</span><nav aria-label="Dashboard">${navigation.map(([id,i,t]) => `<a href="#admin/${id}" class="nav-item ${view === id ? 'selected' : ''}" ${view === id ? 'aria-current="page"' : ''}>${icon(i)}${t}</a>`).join('')}</nav><div class="sidebar-bottom"><div class="sidebar-tip"><span>${icon('leaf')} Mehr Raum für dein Business.</span><p>Eine gute Planung beginnt mit dem passenden Angebot.</p><a href="#book">Buchungsseite ansehen ${icon('external')}</a></div><a class="nav-item ${view === 'settings' ? 'selected' : ''}" href="#admin/settings">${icon('settings')}Einstellungen</a><div class="profile"><span class="avatar tone-1">e.</span><div><strong>envion booking</strong><small>Lokale Verwaltung</small></div><a href="#home" class="icon-button" aria-label="Arbeitsbereich verlassen">${icon('logout')}</a></div></div></aside><div class="admin-main"><header class="admin-header"><div class="breadcrumb"><button class="icon-button mobile-menu" data-action="menu" aria-label="Menü öffnen" aria-expanded="false">${icon('menu')}</button><span>Arbeitsbereich</span><span>/</span><strong>${title}</strong></div><div class="header-right"><a class="public-link" href="#book">Buchungsseite ${icon('external')}</a><button class="icon-button" data-action="reload" aria-label="Daten aktualisieren">${icon('calendar')}</button></div></header><main id="main" class="dashboard-content"><div class="mode-notice">${icon('lock')}<span>Lokale Verwaltung · Änderungen werden gespeichert. Die Benutzeranmeldung ist noch nicht verfügbar.</span></div>${adminContent()}</main><footer class="admin-footer"><span>Mit Klarheit durch deinen Tag.</span><span>powered by <strong>envion.</strong></span></footer></div></div>`;
}
function pageHeading(eyebrow, title, subtitle, action = '') {
  return `<div class="page-heading"><div><span class="eyebrow">${eyebrow}</span><h1>${title}</h1><p>${subtitle}</p></div>${action}</div>`;
}
function adminContent() {
  return ({ overview: overviewPage, appointments: appointmentsPage, messages: messagesPage, services: servicesPage, team: teamPage, settings: settingsPage })[view]();
}
function overviewPage() {
  const activeTeam = state.team.items.filter(member => member.aktiv);
  const stats = [
    ['Leistungen', state.services.loaded ? state.services.items.length : '—', 'layers', 'Dein aktuelles Angebot', 'mint'],
    ['Aktive Mitarbeitende', state.team.loaded ? activeTeam.length : '—', 'team', 'Dein Team im Überblick', 'peach'],
    ['Termine heute', state.appointments.loaded ? state.appointments.items.filter(item => item.start_at.slice(0,10) === dayKey() && ['gebucht','bestaetigt'].includes(item.status)).length : '—', 'calendar', 'Gebuchte und bestätigte Termine', 'lavender'],
    ['Nachrichten', '—', 'message', 'Postfach noch nicht verfügbar', 'sand'],
  ];
  return `${pageHeading(dateLabel(dayKey(), { weekday: 'long', year: 'numeric' }).toUpperCase(), welcomeName ? `Willkommen, ${esc(welcomeName)}<span class="green">.</span>` : 'Guter Tag. Guter Überblick<span class="green">.</span>', 'Leistungen und Team an einem Ort. Direkt mit deinem System verbunden.', `<a href="#book" class="btn btn-primary">${icon('plus')} Neuer Termin</a>`)}<div class="stats-grid">${stats.map(([label,value,i,note,color]) => `<article class="stat-card"><div><span>${label}</span><span class="stat-icon ${color}">${icon(i)}</span></div><strong>${value}</strong><small>${note}</small></article>`).join('')}</div><div class="overview-grid"><section class="panel today-panel"><div class="panel-heading"><div><h2>Dein Unternehmen im Überblick</h2><p>Deine Leistungen und das Team dahinter.</p></div><a class="text-link" href="#admin/services">Leistungen ${icon('arrow')}</a></div>${listState('services','Dein Angebot beginnt hier.','Lege deine erste Leistung mit Dauer und Preis an.') || `<div class="agenda">${state.services.items.map((service,i) => `<button class="agenda-row" data-action="edit-service" data-id="${service.id}"><span class="large-icon tone-${i % 4}">${icon('layers')}</span><div class="agenda-person"><strong>${esc(service.name)}</strong><span>${service.dauer_minuten} Minuten</span></div><strong>${money(service.preis)}</strong>${icon('chevron')}</button>`).join('')}</div>`}<div class="panel-footnote">${icon('check')} Alle angezeigten Einträge stammen aus deinem System.</div></section><aside class="overview-aside"><section class="focus-card"><span class="eyebrow">MEHR ZEIT FÜR DAS WESENTLICHE</span><h2>Dein Business.<br>Dein Rhythmus.</h2><p>Plane Arbeitszeiten, ordne Leistungen zu und halte Abwesenheiten aktuell.</p><div class="focus-art"><span></span><span></span><span></span>${icon('leaf')}</div><a href="#admin/team">Team & Zeiten planen ${icon('arrow')}</a></section><section class="panel team-summary"><div class="panel-heading"><h2>Dein Team</h2><a href="#admin/team" class="icon-button" aria-label="Team verwalten">${icon('arrow')}</a></div>${listState('team','Platz für dein Team.','Füge Mitarbeitende hinzu.') || (activeTeam.length ? activeTeam.map((member,i) => `<div class="team-mini">${avatar(member.name,i)}<div><strong>${esc(member.name)}</strong><small>Aktives Teammitglied</small></div><span class="tiny-dot"></span></div>`).join('') : '<p class="muted padded">Aktuell sind keine Teammitglieder aktiv.</p>')}</section></aside></div>`;
}
function appointmentsPage() {
  const labels = {gebucht:'Gebucht', bestaetigt:'Bestätigt', abgeschlossen:'Abgeschlossen', storniert:'Storniert'};
  return `${pageHeading('GUT ORGANISIERT','Deine Termine<span class="green">.</span>','Alle gespeicherten Termine, neueste zuerst.', `<a href="#book" class="btn btn-primary">${icon('plus')} Neuer Termin</a>`)}<section class="panel">${listState('appointments','Noch keine Termine gebucht.','Neue Buchungen erscheinen hier automatisch.') || `<div class="agenda">${state.appointments.items.map(item => `<article class="agenda-row"><span class="large-icon mint">${icon('calendar')}</span><div class="agenda-person"><strong>${esc(item.kunde_name || 'Kunde #' + item.kunde_id)} · ${esc(item.service_name || 'Leistung #' + item.service_id)}</strong><span>${dateLabel(item.start_at.slice(0,10),{year:'numeric'})} · ${clockLabel(item.start_at)} – ${clockLabel(item.ende_at)} Uhr</span><span>${esc(item.mitarbeiter_name || 'Mitarbeiter #' + item.mitarbeiter_id)} · Nr. ${item.id} · ${money(item.preis_snapshot)}</span></div><span class="badge ${item.status === 'storniert' ? 'storniert' : 'bestaetigt'}">${esc(labels[item.status] || item.status)}</span><button class="text-button danger" data-action="delete-appointment" data-id="${item.id}" aria-label="Termin ${item.id} löschen">Löschen</button></article>`).join('')}</div>`}</section>`;
}
function messagesPage() {
  return `${pageHeading('IM GESPRÄCH BLEIBEN','Dein Postfach<span class="green">.</span>','Hier ist künftig Platz für deine Kundenkommunikation.')}<section class="panel">${empty('Das Postfach ist noch nicht verfügbar.','Nachrichten können derzeit weder empfangen noch gesendet werden.','message')}</section>`;
}
function servicesPage() {
  return `${pageHeading('DEIN ANGEBOT','Leistungen, die passen<span class="green">.</span>','Was du anbietest. Wie lange es dauert. Was es kostet.', `<button class="btn btn-primary" data-action="edit-service">${icon('plus')} Leistung hinzufügen</button>`)}${listState('services','Dein Angebot beginnt hier.','Lege deine erste Leistung mit Dauer und Preis an.') || `<div class="service-admin-grid">${state.services.items.map((service,i) => `<article class="panel service-admin-card"><div class="service-card-top"><span class="large-icon tone-${i % 4}">${icon(['message','spark','layers'][i % 3])}</span><button class="icon-button" data-action="edit-service" data-id="${service.id}" aria-label="${esc(service.name)} bearbeiten">${icon('edit')}</button></div><span class="eyebrow">LEISTUNG ${String(i + 1).padStart(2,'0')}</span><h2>${esc(service.name)}</h2><div class="service-card-meta"><span>${icon('clock')} ${service.dauer_minuten} Minuten</span><strong>${money(service.preis)}</strong></div><div class="service-card-footer"><span class="badge bestaetigt"><i></i>Im Angebot</span><button class="text-button danger" data-action="delete-service" data-id="${service.id}">Entfernen</button></div></article>`).join('')}</div>`}`;
}
function teamPage() {
  return `${pageHeading('ZUSAMMEN MEHR MÖGLICH MACHEN','Ein gutes Team<span class="green">.</span>','Menschen, Leistungen und Arbeitszeiten an einem Ort.', `<button class="btn btn-primary" data-action="setup-member">${icon('plus')} Teammitglied hinzufügen</button>`)}${listState('team','Platz für dein Team.','Füge deine ersten Mitarbeitenden hinzu.') || `<div class="team-grid">${state.team.items.map((member,i) => `<article class="panel member-card"><div class="member-top">${avatar(member.name,i)}<span class="badge ${member.aktiv ? 'bestaetigt' : 'storniert'}"><i></i>${member.aktiv ? 'Aktiv' : 'Inaktiv'}</span></div><h2>${esc(member.name)}</h2><p>${esc(member.email || 'Keine E-Mail hinterlegt')}</p><div class="member-actions"><button class="btn btn-subtle" data-action="member-plan" data-id="${member.id}">${icon('calendar')} Zeiten & Leistungen</button><button class="icon-button" data-action="edit-member" data-id="${member.id}" aria-label="${esc(member.name)} bearbeiten">${icon('edit')}</button></div>${member.aktiv ? `<button class="text-button danger member-deactivate" data-action="deactivate-member" data-id="${member.id}">Teammitglied deaktivieren</button>` : '<p class="fine-print">Über „Bearbeiten“ wieder aktivieren.</p>'}</article>`).join('')}</div>`}`;
}
function settingsPage() {
  const capabilities = [['Leistungen & Mitarbeitende','Eingerichtet',true],['Zuordnungen, Zeiten & Abwesenheiten','Eingerichtet',true],['Startzeiten & Terminbuchung','Eingerichtet',true],['Gastkontakt für die Buchung','Eingerichtet',true],['Verifiziertes Kundenkonto','Nicht verfügbar',false],['Anmeldung & Berechtigungen','Nicht verfügbar',false],['Terminliste','Eingerichtet',true],['Termine löschen','Eingerichtet',true],['Terminänderungen & Stornierung','Nicht verfügbar',false],['Nachrichten & E-Mail-Versand','Nicht verfügbar',false]];
  return `${pageHeading('ALLES AN SEINEM PLATZ','Dein Arbeitsbereich<span class="green">.</span>','Deine Verbindung und der aktuelle Funktionsumfang.')}<div class="settings-grid"><section class="panel settings-panel"><span class="large-icon mint">${icon('settings')}</span><h2>Mit deinem System verbunden.</h2><p>Das Frontend verwendet ausschließlich deine Backend-Daten. Änderungen und Buchungen werden direkt an dein System übermittelt.</p><div class="integration-list"><div><span>Leistungen</span><strong>${state.services.loaded ? 'Verbunden' : 'Nicht geladen'}</strong></div><div><span>Mitarbeitende</span><strong>${state.team.loaded ? 'Verbunden' : 'Nicht geladen'}</strong></div><div><span>Termine</span><strong>${state.appointments.loaded ? 'Verbunden' : 'Nicht geladen'}</strong></div></div>${state.services.error ? errorBanner(state.services.error) : ''}${state.team.error ? errorBanner(state.team.error) : ''}${state.appointments.error ? errorBanner(state.appointments.error) : ''}<button class="btn btn-subtle" data-action="reload">Daten neu laden ${icon('arrow')}</button><div class="info-box">Buchungen erfolgen mit Name und E-Mail als neuem Gastkontakt. Kundenkonten, E-Mail-Verifizierung und eine Suche nach bestehenden Kunden sind nicht verfügbar.</div></section><section class="panel settings-panel"><span class="eyebrow">FUNKTIONSÜBERSICHT</span><h2>Klarheit auf einen Blick.</h2><div class="integration-list">${capabilities.map(([title,label,available]) => `<div><span>${icon(available ? 'check' : 'clock')}${title}</span><small class="${available ? 'green' : 'muted'}">${label}</small></div>`).join('')}</div><div class="info-box">Die Benutzeranmeldung und Berechtigungsprüfung fehlen im Backend. Die lokale Verwaltung ist deshalb noch kein geschützter Zugang für einen öffentlichen Betrieb.</div></section></div>`;
}
function bookPage() {
  if (completedBooking) return confirmationPage();
  const service = getService(booking.service), member = selectedMember();
  const progress = ['Leistung','Wunschtermin','Buchung'];
  return `${header()}<main id="main" class="booking-layout wrap"><div class="booking-intro"><span class="eyebrow">EIN KLEINER SCHRITT. EIN GUTER MOMENT.</span><h1>Zeit für <span class="serif">deinen Termin.</span></h1><p>Wähle, was zu dir passt. Wir freuen uns auf dich.</p></div><div class="booking-notice">${icon('calendar')} Wähle deinen Termin und ergänze anschließend deine Kontaktdaten.</div><div class="booking-columns"><section class="panel booking-panel" aria-busy="${submitting}"><ol class="booking-progress">${progress.map((label,i) => `<li class="${booking.step === i + 1 ? 'current' : ''} ${booking.step > i + 1 ? 'complete' : ''}"><span>${booking.step > i + 1 ? icon('check') : i + 1}</span>${label}</li>`).join('')}</ol><div class="booking-stage">${booking.step === 1 ? bookingServices() : booking.step === 2 ? bookingTimes() : bookingDetails()}</div></section><aside class="booking-summary"><span class="eyebrow">DEIN TERMIN AUF EINEN BLICK</span><h2>Ein guter Plan<span class="green">.</span></h2><div class="summary-art">${icon('leaf')}<span>Raum für dich.</span></div><div class="summary-line">${icon('layers')}<div><small>Deine Leistung</small><strong>${esc(service?.name || 'Noch nicht ausgewählt')}</strong></div></div><div class="summary-line">${icon('team')}<div><small>Deine Ansprechperson</small><strong>${esc(member?.name || 'Du hast die Wahl')}</strong></div></div><div class="summary-line">${icon('calendar')}<div><small>Dein Wunschtermin</small><strong>${booking.start ? `${dateLabel(booking.day)} · ${clockLabel(booking.start)} Uhr` : 'Finden wir gleich gemeinsam'}</strong></div></div><div class="summary-total"><span>${service ? `${slots.duration || service.dauer_minuten} Minuten` : 'Dauer & Preis'}</span><strong>${service ? money(service.preis) : '—'}</strong></div><p class="fine-print">Preis laut aktuellem Angebot. Deine Buchung wird erst beim Absenden gespeichert. Es erfolgt keine Online-Zahlung.</p><button class="text-link" data-action="contact">Eine Frage vorab? ${icon('arrow')}</button></aside></div></main>${footer()}`;
}
function bookingServices() {
  return `<span class="eyebrow">SCHRITT 01</span><h2>Was können wir für dich tun?</h2><p class="muted">Wähle deine gewünschte Leistung aus.</p>${listState('services','Noch keine Leistungen verfügbar.','Bitte versuche es später noch einmal.') || `<div class="booking-services">${state.services.items.map((service,i) => `<button class="service-choice ${booking.service === service.id ? 'selected' : ''}" data-action="select-service" data-id="${service.id}" aria-pressed="${booking.service === service.id}"><span class="large-icon tone-${i % 4}">${icon(['message','spark','layers'][i % 3])}</span><span><strong>${esc(service.name)}</strong><small>${icon('clock')} ${service.dauer_minuten} Minuten</small></span><strong>${money(service.preis)}</strong><span class="radio-mark">${booking.service === service.id ? icon('check') : ''}</span></button>`).join('')}</div>`}<div class="booking-buttons"><span>Alles beginnt mit dem passenden Angebot.</span><button class="btn btn-primary" data-action="booking-next" ${!getService(booking.service) || state.services.loading || state.services.error ? 'disabled' : ''}>Wunschtermin wählen ${icon('arrow')}</button></div>`;
}
function bookingTimes() {
  const weekStart = booking.weekStart || weekMonday(booking.day);
  const slotContent = members.loading ? loadingMessage('Ansprechpersonen werden geladen …')
    : members.error ? ''
    : slots.loading ? loadingMessage('Verfügbare Zeiten werden geladen …')
    : slots.error ? errorBanner(slots.error,'retry-slots')
    : !booking.member ? '<p class="info-box">Wähle zuerst eine verfügbare Ansprechperson.</p>'
    : slots.items.length ? slots.items.map(start => `<button class="${booking.start === start ? 'selected' : ''}" data-action="select-time" data-value="${esc(start)}" aria-pressed="${booking.start === start}">${clockLabel(start)}</button>`).join('')
    : '<p class="info-box">An diesem Tag ist kein Termin frei. Wähle einen anderen Tag oder eine andere Person.</p>';
  return `<span class="eyebrow">SCHRITT 02</span><h2>Wann passt es dir am besten?</h2><p class="muted">Ein guter Moment, mit der richtigen Person.</p>${bookingError ? `<p class="form-error" role="alert">${esc(bookingError)}</p>` : ''}<span class="field-label">Deine Ansprechperson</span>${members.error ? errorBanner(members.error,'retry-members') : `<div class="member-choices">${members.items.map((member,i) => `<button class="member-choice ${booking.member === member.id ? 'selected' : ''}" data-action="select-member" data-id="${member.id}" aria-pressed="${booking.member === member.id}">${avatar(member.name,i)}<span>${esc(member.name)}</span>${booking.member === member.id ? icon('check') : ''}</button>`).join('') || (members.loading ? loadingMessage('Ansprechpersonen werden geladen …') : '<p class="info-box">Für diese Leistung ist aktuell keine Ansprechperson verfügbar.</p>')}</div>`}<div class="calendar-selection"><div class="calendar-heading"><h3>${dateLabel(weekStart,{month:'long',year:'numeric',day:undefined})}</h3><div><button class="icon-button" data-action="week" data-value="-7" ${weekStart <= weekMonday(dayKey()) ? 'disabled' : ''} aria-label="Vorherige Woche"><span class="rotate">${icon('chevron')}</span></button><button class="icon-button" data-action="week" data-value="7" aria-label="Nächste Woche">${icon('chevron')}</button></div></div><div class="date-strip">${Array.from({length:7},(_,i) => { const day = addDays(weekStart,i); return `<button class="${booking.day === day ? 'selected' : ''}" data-action="select-day" data-value="${day}" aria-pressed="${booking.day === day}" aria-label="${dateLabel(day,{weekday:'long',year:'numeric'})}" ${day < dayKey() ? 'disabled' : ''} ${day === dayKey() ? 'aria-current="date"' : ''}><small>${dateAt(day).toLocaleDateString('de-DE',{weekday:'short'})}</small><strong>${dateAt(day).getDate()}</strong><i></i></button>`; }).join('')}</div><label class="date-jump">Anderes Datum wählen<input type="date" id="booking-date" value="${booking.day}" min="${dayKey()}"></label></div><div class="slots-heading"><span class="field-label">Freie Startzeiten · Europe/Berlin</span><button class="text-button" data-action="retry-slots" ${!booking.member || slots.loading ? 'disabled' : ''}>Aktualisieren</button></div><div class="time-slots" aria-busy="${slots.loading}">${slotContent}</div><p class="fine-print slot-legend">Alle angezeigten Startzeiten sind frei. Ob andere Zeiten gebucht, gesperrt oder außerhalb der Arbeitszeit sind, lässt sich derzeit nicht unterscheiden.</p><div class="booking-buttons"><button class="btn btn-subtle" data-action="booking-back">Zurück</button><button class="btn btn-primary" data-action="booking-next" ${!readySlot() ? 'disabled' : ''}>Weiter zur Buchung ${icon('arrow')}</button></div>`;
}
function unknownBookingNotice() {
  return `<div class="error-banner" role="alert"><strong>Bitte prüfe zuerst den Buchungsstatus.</strong><p>Nach dem Absenden wurde keine eindeutige Bestätigung empfangen. Der Termin könnte bereits gespeichert sein. Bitte lass das Unternehmen den Status prüfen, bevor du erneut buchst.</p><button class="text-button" data-action="review-unknown">Buchungsstatus wurde geprüft</button></div>`;
}
function bookingDetails() {
  return `<span class="eyebrow">SCHRITT 03</span><h2>Ein letzter Blick. Dann steht dein Termin.</h2><p class="muted">Prüfe deine Auswahl und ergänze deine Kontaktdaten.</p>${bookingOutcomeUnknown ? unknownBookingNotice() : ''}<form id="booking-form">
    <label for="customer-name">Dein Name<input id="customer-name" name="name" autocomplete="name" maxlength="100" value="${esc(booking.details.name)}" ${submitting ? 'disabled' : ''} required></label>
    <label for="customer-email">E-Mail-Adresse<input id="customer-email" name="email" type="email" autocomplete="email" maxlength="150" value="${esc(booking.details.email)}" ${submitting ? 'disabled' : ''} required></label>
    <p class="fine-print">Deine Angaben werden als Kontakt für diese Buchung gespeichert. Es wird kein Kundenkonto angelegt oder auf bestehende Kundendaten zugegriffen.</p>
    <div class="info-box">Mit „Termin buchen“ wird die Buchung gespeichert. Sichere anschließend die Buchungsnummer oder Kalenderdatei. Ein automatischer E-Mail-Versand ist noch nicht verfügbar.</div>
    <p class="form-error" role="alert">${esc(bookingError)}</p><div class="booking-buttons"><button type="button" class="btn btn-subtle" data-action="booking-back" ${submitting ? 'disabled' : ''}>Zurück</button><button type="submit" class="btn btn-primary" ${submitting || bookingOutcomeUnknown || !readySlot() ? 'disabled' : ''}>${submitting ? 'Termin wird gebucht …' : 'Termin buchen'} ${icon('check')}</button></div></form>`;
}
function confirmationPage() {
  const record = completedBooking;
  return `${header()}<main id="main" class="confirmation wrap"><div class="confirmation-icon">${icon('check')}</div><span class="eyebrow">EIN GUTER MOMENT.</span><h1>Dein Plan <span class="serif">steht.</span></h1><p>Dein Termin wurde erfolgreich gebucht und gespeichert.</p><div class="confirmation-card panel"><span class="badge bestaetigt"><i></i>Gebucht · Nr. ${record.termin_id}</span><h2>${esc(record.service_name)}</h2><div>${icon('calendar')}${dateLabel(record.start_at.slice(0,10),{weekday:'long',year:'numeric'})}</div><div>${icon('clock')}${clockLabel(record.start_at)} – ${clockLabel(record.ende_at)} Uhr · Europe/Berlin</div><div>${icon('team')}${esc(record.member_name)}</div><div class="summary-total"><span>Gebucht für</span><strong class="confirmation-name">${esc(record.customer_name)}</strong></div></div>${slots.loading ? loadingMessage('Die verfügbaren Zeiten werden aktualisiert …') : slots.error ? `<div class="error-banner" role="alert">Deine Buchung ist gespeichert. Die verbleibenden Zeiten konnten noch nicht aktualisiert werden. <button class="text-button" data-action="retry-slots">Zeiten neu laden</button></div>` : '<p class="fine-print">Die verfügbaren Zeiten wurden aktualisiert.</p>'}<p class="fine-print">Bitte sichere deine Buchungsnummer. Es erfolgt kein automatischer E-Mail-Versand.</p><div class="confirmation-actions"><button class="btn btn-primary" data-action="download-calendar">${icon('calendar')} Kalenderdatei herunterladen</button><button class="btn btn-subtle" data-action="new-booking">Weiteren Termin auswählen</button></div><a class="text-link" href="#home">Zurück zur Startseite ${icon('arrow')}</a></main>${footer()}`;
}
function captureBookingDraft() {
  const form = $('#booking-form');
  if (form?.tagName === 'FORM' && !submitting && !completedBooking) {
    const name = $('[name="name"]',form), email = $('[name="email"]',form);
    if (name && email && !name.disabled) booking.details = {name:name.value, email:email.value};
  }
}
function render() {
  captureBookingDraft();
  const active = document.activeElement;
  const focusAction = active?.dataset?.action;
  const focusId = active?.dataset?.id;
  const focusValue = active?.dataset?.value;
  const hash = location.hash || '#home';
  if (hash === '#admin') {
    $('#app').innerHTML = workspaceEntry();
    document.title = 'Arbeitsbereich · envion booking';
  } else if (hash.startsWith('#admin/')) {
    const requestedView = hash.split('/')[1];
    view = ['overview','appointments','messages','services','team','settings'].includes(requestedView) ? requestedView : 'overview';
    $('#app').innerHTML = adminPage();
    document.title = `${navigation.find(item => item[0] === view)?.[2] || 'Einstellungen'} · envion booking`;
  } else if (hash.startsWith('#book')) {
    $('#app').innerHTML = bookPage();
    document.title = 'Deinen Termin buchen · envion booking';
  } else {
    $('#app').innerHTML = homePage();
    document.title = 'envion · Zeit für das Wesentliche';
  }
  if (focusAction && !$('#modal').open) {
    // Values originate from internal control identifiers, never from customer input.
    const selector = `[data-action="${focusAction}"]${focusId ? `[data-id="${focusId}"]` : ''}${focusValue ? `[data-value="${focusValue}"]` : ''}`;
    $('#app')?.querySelector?.(selector)?.focus({preventScroll:true});
  }
}
function navigate() {
  closeModal(); checkCalendarClock(); render();
  if (location.hash === '#how') $('#how')?.scrollIntoView({behavior:'smooth'});
  else window.scrollTo({top:0});
  if (location.hash.startsWith('#book') || location.hash.startsWith('#admin/')) loadCatalog();
  if (location.hash.startsWith('#book') && booking.needsReload && !completedBooking && !submitting) {
    if (getService(booking.service)) { booking.step = 2; loadMembers(); }
    else { booking = freshBooking(); render(); }
  }
}
async function serviceEditor(id) {
  const revision = openModal(`<h2 id="modal-title">${id ? 'Leistung bearbeiten' : 'Neue Leistung'}</h2>${loadingMessage('Formular wird vorbereitet …')}`);
  try {
    const service = id ? await api.service(id) : null;
    if (revision !== modalRevision || !$('#modal').open) return;
    openModal(`<span class="eyebrow">DEIN ANGEBOT</span><h2 id="modal-title">${id ? 'Leistung bearbeiten' : 'Neue Leistung'}</h2><form id="service-form" data-id="${id || ''}"><label>Name der Leistung<input name="name" maxlength="100" value="${esc(service?.name)}" required></label><div class="form-grid"><label>Preis in Euro<input name="preis" type="number" min="0.01" max="99999999.99" step="0.01" value="${esc(service?.preis)}" required></label><label>Dauer in Minuten<input name="dauer_minuten" type="number" min="1" max="1440" step="1" value="${service?.dauer_minuten || 30}" required></label></div><p class="form-error" role="alert"></p><button class="btn btn-primary full" type="submit">${icon('check')} Leistung speichern</button></form>`);
  } catch (error) {
    if (revision === modalRevision) openModal(`<h2 id="modal-title">Leistung nicht geladen</h2>${errorBanner(error.message,'edit-service').replace('data-action="edit-service"','data-action="edit-service" data-id="' + id + '"')}`);
  }
}
let employeeSetup = null;
const weekdayNames = ['Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag'];
async function startEmployeeSetup() {
  if (employeeSetup?.saving) return;
  await loadResource('services',true);
  if (!state.services.loaded || !state.services.items.length) {
    openModal(`<h2 id="modal-title">Zuerst dein Angebot vorbereiten</h2><p>${esc(state.services.error || 'Lege mindestens eine Leistung an, bevor du ein Teammitglied einrichtest.')}</p><a class="btn btn-primary" href="#admin/services">Zu den Leistungen</a>`);
    return;
  }
  employeeSetup = {step:1,name:'',email:'',services:[],hours:weekdayNames.map((_,i)=>({wochentag:i+1,startzeit:'09:00:00',endzeit:'17:00:00'})),absences:[],id:null,saving:false,completed:false,error:'',halted:false,unknown:false,progress:[]};
  renderEmployeeSetup();
}
function setupReview(draft) {
  return `<div class="detail-list"><div><span>Name</span><strong>${esc(draft.name)}</strong></div><div><span>E-Mail</span><strong>${esc(draft.email || 'Nicht angegeben')}</strong></div><div><span>Leistungen</span><strong>${draft.services.map(id=>esc(getService(id)?.name || 'Leistung')).join(', ')}</strong></div></div><h3>Wochenarbeitszeiten</h3><div class="plan-rows">${draft.hours.map(hours=>`<div><span>${weekdayNames[hours.wochentag-1]}</span><strong>${hours.startzeit.slice(0,5)} – ${hours.endzeit.slice(0,5)}</strong></div>`).join('')}</div><h3 class="setup-subheading">Individuelle Abwesenheiten</h3>${draft.absences.length ? `<div class="plan-rows">${draft.absences.map(absence=>`<div><span>${esc(absence.grund)}<small>${dateLabel(absence.start_at.slice(0,10),{year:'numeric'})} ${clockLabel(absence.start_at)} – ${dateLabel(absence.ende_at.slice(0,10),{year:'numeric'})} ${clockLabel(absence.ende_at)}</small></span></div>`).join('')}</div>` : '<p class="muted">Keine datierten Sperrzeiten geplant.</p>'}`;
}
function renderEmployeeSetup() {
  const draft = employeeSetup;
  if (!draft) return;
  const labels=['Person','Leistungen','Woche','Abwesenheiten','Prüfen'];
  const absenceDraft=draft.absenceDraft || {};
  let fields = '';
  if (draft.step === 1) fields = `<h3>Wer kommt ins Team?</h3><label>Name<input name="name" maxlength="100" value="${esc(draft.name)}" autocomplete="off" required></label><label>E-Mail <span class="muted">(optional)</span><input name="email" type="email" maxlength="150" value="${esc(draft.email)}" autocomplete="off"></label>`;
  if (draft.step === 2) fields = `<h3>Welche Leistungen bietet die Person an?</h3><div class="setup-services">${state.services.items.map(service=>`<label class="checkbox-label"><input name="service-${service.id}" type="checkbox" ${draft.services.includes(service.id)?'checked':''}><span>${esc(service.name)}<small>${service.dauer_minuten} Min. · ${money(service.preis)}</small></span></label>`).join('')}</div><p class="fine-print">Wähle mindestens eine Leistung. Die Zuordnung kannst du später ändern.</p>`;
  if (draft.step === 3) fields = `<h3>Wie sieht die Woche aus?</h3><p class="fine-print">Die Zeiten gelten automatisch für Montag bis Sonntag. Über den Stift kannst du einzelne Tage anpassen.</p><div class="form-grid"><label>Beginn für alle Tage<input type="time" data-week-time="start" value="${draft.hours[0]?.startzeit.slice(0,5)||'09:00'}"></label><label>Ende für alle Tage<input type="time" data-week-time="end" value="${draft.hours[0]?.endzeit.slice(0,5)||'17:00'}"></label></div><div class="setup-week">${weekdayNames.map((day,index)=>{const hours=draft.hours.find(item=>item.wochentag===index+1);return `<div class="setup-day"><label class="checkbox-label"><input type="checkbox" name="day-${index+1}" ${hours?'checked':''}><span>${day}</span></label><label><span class="sr-only">${day} Beginn</span><input type="time" name="start-${index+1}" value="${hours?.startzeit.slice(0,5)||'09:00'}" aria-label="${day} Beginn" readonly></label><span>–</span><label><span class="sr-only">${day} Ende</span><input type="time" name="end-${index+1}" value="${hours?.endzeit.slice(0,5)||'17:00'}" aria-label="${day} Ende" readonly></label><button type="button" class="icon-button" data-action="unlock-setup-day" aria-label="${day} bearbeiten">${icon('edit')}</button></div>`;}).join('')}</div>`;
  if (draft.step === 4) fields = `<h3>Individuelle Abwesenheiten</h3><p class="fine-print">Optional: Abwesenheiten für konkrete Daten. Gemeinsame tägliche Pausen gelten automatisch auch für dieses Teammitglied.</p><div class="plan-rows">${draft.absences.map((absence,index)=>`<div><span>${esc(absence.grund)}<small>${dateLabel(absence.start_at.slice(0,10))} ${clockLabel(absence.start_at)} – ${dateLabel(absence.ende_at.slice(0,10))} ${clockLabel(absence.ende_at)}</small></span><button type="button" class="icon-button" data-action="setup-remove-absence" data-id="${index}" aria-label="Geplante Sperrzeit entfernen">${icon('trash')}</button></div>`).join('')}</div><input type="hidden" name="art" value="Abwesenheit"><div class="form-grid"><label>Von<input name="start_at" type="datetime-local" value="${esc(absenceDraft.start_at)}"></label><label>Bis<input name="ende_at" type="datetime-local" value="${esc(absenceDraft.ende_at)}"></label></div><label>Hinweis <span class="muted">(optional)</span><input name="grund" maxlength="230" value="${esc(absenceDraft.grund)}"></label><button type="button" class="btn btn-subtle" data-action="setup-add-absence">${icon('plus')} Zur Planung hinzufügen</button>`;
  if (draft.step === 5) fields = setupReview(draft);
  const result = draft.completed ? '<div class="info-box" role="status">Das Teammitglied wurde eingerichtet. Alle geplanten Schritte wurden gespeichert.</div>'
    : draft.halted ? `<div class="error-banner" role="alert"><strong>${draft.id?'Einrichtung teilweise gespeichert':'Einrichtung nicht abgeschlossen'}</strong><p>${esc(draft.error)}</p><p>${draft.unknown?'Der letzte Schreibvorgang hat kein eindeutiges Ergebnis. Prüfe den gespeicherten Stand vor weiteren Änderungen.':'Bereits bestätigte Schritte bleiben gespeichert. Du kannst sie anschließend gezielt bearbeiten.'}</p></div>`
    : '';
  const progress = draft.progress.length ? `<ol class="setup-progress-log">${draft.progress.map(item=>`<li>${icon('check')}${esc(item)}</li>`).join('')}</ol>` : '';
  openModal(`<span class="eyebrow">TEAMMITGLIED EINRICHTEN</span><h2 id="modal-title">Ein guter Start im Team.</h2><ol class="setup-steps">${labels.map((label,index)=>`<li class="${draft.step===index+1?'current':''}">${index+1}. ${label}</li>`).join('')}</ol>${result}<form id="setup-form"><fieldset ${draft.saving || draft.halted || draft.completed?'disabled':''}>${fields}<p class="form-error" role="alert"></p>${!draft.halted&&!draft.completed?`<div class="booking-buttons">${draft.step>1?'<button type="button" class="btn btn-subtle" data-action="setup-back">Zurück</button>':'<span>Noch nicht gespeichert.</span>'}<button class="btn btn-primary" type="submit">${draft.saving?'Einrichtung wird gespeichert …':draft.step===5?'Einrichtung speichern':'Weiter'} ${icon('arrow')}</button></div>`:''}</fieldset></form>${progress}${draft.saving?loadingMessage('Die Einrichtung wird Schritt für Schritt gespeichert …'):''}${draft.completed||draft.halted?`<div class="dialog-actions">${draft.id?`<button class="btn btn-primary" data-action="member-plan" data-id="${draft.id}">Gespeicherten Stand bearbeiten</button>`:draft.unknown?'<a class="btn btn-primary" href="#admin/team">Teamübersicht prüfen</a>':'<button class="btn btn-primary" data-action="setup-correct">Angaben korrigieren</button>'}</div>`:''}<p class="fine-print">Die Einrichtung verwendet mehrere vorhandene Speichervorgänge. Bei einem Fehler werden bereits gespeicherte Schritte angezeigt.</p>`);
}
function captureSetupStep(payload, validate = true) {
  const draft = employeeSetup;
  if (draft.step === 4) draft.absenceDraft={...payload};
  if (draft.step === 1) {
    draft.name = payload.name.trim(); draft.email = payload.email.trim();
    if (validate && !draft.name) throw new Error('Bitte gib einen Namen ein.');
  }
  if (draft.step === 2) {
    draft.services = state.services.items.filter(service=>payload[`service-${service.id}`]==='on').map(service=>service.id);
    if (validate && !draft.services.length) throw new Error('Wähle mindestens eine Leistung aus.');
  }
  if (draft.step === 3) {
    draft.hours = weekdayNames.flatMap((_,index)=>payload[`day-${index+1}`]==='on'?[{wochentag:index+1,startzeit:withSeconds(payload[`start-${index+1}`]),endzeit:withSeconds(payload[`end-${index+1}`])}]:[]);
    if (validate) validateSetup(draft);
  }
}
function captureSetupAbsence(payload) {
  if (!payload.start_at && !payload.ende_at && !payload.grund) return;
  if (!payload.start_at || !payload.ende_at || payload.start_at >= payload.ende_at) throw new Error('Bitte gib einen vollständigen Zeitraum an. Das Ende muss nach dem Beginn liegen.');
  const entry={start_at:withSeconds(payload.start_at),ende_at:withSeconds(payload.ende_at),grund:payload.art+(payload.grund.trim()?`: ${payload.grund.trim()}`:'')};
  if (employeeSetup.absences.some(item=>entry.start_at<item.ende_at && entry.ende_at>item.start_at)) throw new Error('Diese Sperrzeit überschneidet sich mit einer bereits geplanten Pause oder Abwesenheit.');
  employeeSetup.absences.push(entry);
  employeeSetup.absenceDraft={};
}
async function saveEmployeeSetup() {
  const draft=employeeSetup;
  if (!draft || draft.saving || draft.halted || draft.completed) return;
  validateSetup(draft);
  draft.saving=true; renderEmployeeSetup();
  try {
    const saved=await api.saveMember({name:draft.name,email:draft.email||null});
    if (!positiveId(saved?.id)) throw new Error('Der neue Mitarbeiter wurde nicht eindeutig bestätigt.');
    draft.id=saved.id; draft.progress.push('Teammitglied angelegt'); renderEmployeeSetup();
    for (const service of draft.services) {
      await api.assignService(draft.id,service);
      draft.progress.push(`Leistung zugeordnet: ${getService(service)?.name||'Leistung'}`); renderEmployeeSetup();
    }
    for (const hours of draft.hours) {
      await api.saveHours({mitarbeiter_id:draft.id,...hours});
      draft.progress.push(`${weekdayNames[hours.wochentag-1]}: Arbeitszeit gespeichert`); renderEmployeeSetup();
    }
    for (const absence of draft.absences) {
      await api.saveAbsence({mitarbeiter_id:draft.id,...absence});
      draft.progress.push(`${absence.grund}: ${dateLabel(absence.start_at.slice(0,10))} gespeichert`); renderEmployeeSetup();
    }
    draft.completed=true;
  } catch(error) {
    draft.halted=true; draft.error=error.message;
    draft.unknown=!(error instanceof ApiError && error.status>=400 && error.status<500);
  } finally {
    invalidateBooking();
    await loadResource('team',true);
    draft.saving=false;
    renderEmployeeSetup();
  }
}

async function memberEditor(id) {
  const revision = openModal(`<h2 id="modal-title">${id ? 'Teammitglied bearbeiten' : 'Willkommen im Team'}</h2>${loadingMessage('Formular wird vorbereitet …')}`);
  try {
    const member = id ? await api.member(id) : null;
    if (revision !== modalRevision || !$('#modal').open) return;
    openModal(`<span class="eyebrow">DEIN TEAM</span><h2 id="modal-title">${id ? 'Teammitglied bearbeiten' : 'Willkommen im Team'}</h2><form id="member-form" data-id="${id || ''}"><label>Name<input name="name" maxlength="100" value="${esc(member?.name)}" required></label><label>E-Mail-Adresse <span class="muted">(optional)</span><input name="email" type="email" maxlength="150" value="${esc(member?.email)}"></label>${member ? `<label class="checkbox-label"><input type="checkbox" name="aktiv" ${member.aktiv ? 'checked' : ''}><span>Aktives Teammitglied</span></label>` : ''}<p class="form-error" role="alert"></p><button class="btn btn-primary full" type="submit">${icon('check')} Teammitglied speichern</button></form>`);
  } catch (error) {
    if (revision === modalRevision) openModal(`<h2 id="modal-title">Teammitglied nicht geladen</h2>${errorBanner(error.message,'edit-member').replace('data-action="edit-member"','data-action="edit-member" data-id="' + id + '"')}`);
  }
}
async function memberPlan(id) {
  planMember = id;
  const member = getMember(id);
  if (!member) throw new Error('Bitte lade die Teamübersicht erneut.');
  const revision = openModal(`<h2 id="modal-title">${esc(member.name)}</h2>${loadingMessage('Zeiten und Leistungen werden geladen …')}`);
  const results = await Promise.allSettled([api.memberServices(id), api.hours(id), api.absences(id)]);
  if (revision !== modalRevision || !$('#modal').open) return;
  const [assignmentResult, hoursResult, absenceResult] = results;
  planHours = hoursResult.status === 'fulfilled' ? hoursResult.value : [];
  const weekdays = ['Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag'];
  const retry = message => `<div class="error-banner" role="alert">${esc(message)} <button class="text-button" data-action="member-plan" data-id="${id}">Erneut laden</button></div>`;

  let assignmentsHtml;
  if (assignmentResult.status === 'rejected') {
    assignmentsHtml = retry('Die Leistungszuordnungen konnten nicht geladen werden. ' + assignmentResult.reason.message);
  } else if (!state.services.loaded) {
    assignmentsHtml = retry('Der Leistungskatalog konnte nicht geladen werden. Bitte aktualisiere zuerst die Leistungsübersicht.');
  } else {
    assignmentsHtml = `<div class="assignment-list">${state.services.items.map(service => {
      const assigned = assignmentResult.value.some(item => item.id === service.id);
      return `<label class="checkbox-label"><input type="checkbox" data-assignment="${service.id}" data-member="${id}" ${assigned ? 'checked' : ''} ${!member.aktiv && !assigned ? 'disabled' : ''}><span>${esc(service.name)}</span></label>`;
    }).join('') || '<p class="muted">Lege zuerst eine Leistung an.</p>'}</div>`;
  }
  const hoursHtml = hoursResult.status === 'rejected'
    ? retry('Die Arbeitszeiten konnten nicht geladen werden. ' + hoursResult.reason.message)
    : `<div class="plan-rows">${hoursResult.value.sort((a,b) => a.wochentag - b.wochentag || a.startzeit.localeCompare(b.startzeit)).map(hours => `<div><span>${weekdays[hours.wochentag - 1]}</span><strong>${esc(hours.startzeit.slice(0,5))} – ${esc(hours.endzeit.slice(0,5))}</strong><button class="icon-button" data-action="edit-hours" data-id="${hours.id}" data-member="${id}" aria-label="Arbeitszeit bearbeiten">${icon('edit')}</button><button class="icon-button" data-action="delete-hours" data-id="${hours.id}" data-member="${id}" aria-label="Arbeitszeit entfernen">${icon('trash')}</button></div>`).join('') || '<p class="muted">Noch keine Arbeitszeiten hinterlegt.</p>'}</div>`;
  const absencesHtml = absenceResult.status === 'rejected'
    ? retry('Die Abwesenheiten konnten nicht geladen werden. ' + absenceResult.reason.message)
    : `<div class="plan-rows">${absenceResult.value.map(absence => `<div><span>${esc(absence.grund || 'Abwesend')}<small>${dateLabel(absence.start_at.slice(0,10),{year:'numeric'})} ${clockLabel(absence.start_at)} bis ${dateLabel(absence.ende_at.slice(0,10),{year:'numeric'})} ${clockLabel(absence.ende_at)}</small></span><button class="icon-button" data-action="delete-absence" data-id="${absence.id}" data-member="${id}" aria-label="Abwesenheit entfernen">${icon('trash')}</button></div>`).join('') || '<p class="muted">Keine Abwesenheiten eingetragen.</p>'}</div>`;

  openModal(`<span class="eyebrow">TEAM & ZEITEN</span><h2 id="modal-title">${esc(member.name)}</h2><button class="text-link" data-action="edit-member" data-id="${id}">Name, E-Mail und Aktivstatus bearbeiten ${icon('edit')}</button>
    ${!member.aktiv ? '<p class="info-box">Dieses Teammitglied ist deaktiviert. Neue Zuordnungen und Arbeitszeiten sind erst nach der Aktivierung möglich.</p>' : ''}
    <div class="plan-section"><h3>Leistungen</h3>${assignmentsHtml}</div>
    <div class="plan-section"><h3>Regelmäßige Arbeitszeiten</h3>${hoursHtml}
      ${member.aktiv && hoursResult.status === 'fulfilled' ? `<form id="hours-form" data-member="${id}" class="compact-form">
        <label>Wochentag<select name="wochentag">${weekdays.map((day,i) => `<option value="${i + 1}">${day}</option>`).join('')}</select></label>
        <div class="form-grid"><label>Beginn<input name="startzeit" type="time" required></label><label>Ende<input name="endzeit" type="time" required></label></div>
        <label class="checkbox-label"><input type="checkbox" name="ganze_woche" checked><span>Für alle Wochentage übernehmen</span></label><p class="form-error" role="alert"></p><button class="btn btn-subtle full" type="submit">${icon('plus')} Arbeitszeit hinzufügen</button>
      </form>` : ''}
    </div>
    <div class="plan-section"><h3>Pausen für alle Mitarbeitenden</h3><p class="fine-print">Tägliche Pausen ohne Datum – für alle Mitarbeitenden, auch neue Teammitglieder.</p><button class="btn btn-subtle" data-action="team-breaks">${icon('clock')} Tägliche Pausen bearbeiten</button></div><div class="plan-section"><h3>Individuelle Abwesenheiten</h3>${absencesHtml}
      ${absenceResult.status === 'fulfilled' ? `<form id="absence-form" data-member="${id}" class="compact-form">
        <div class="form-grid"><label>Von<input type="datetime-local" name="start_at" required></label><label>Bis<input type="datetime-local" name="ende_at" required></label></div>
        <input type="hidden" name="art" value="Abwesenheit"><p class="fine-print">Dieser Zeitraum gilt für konkrete Daten und wird nicht automatisch wiederholt.</p><label>Hinweis <span class="muted">(optional)</span><input name="grund" maxlength="230"></label>
        <p class="form-error" role="alert"></p><button class="btn btn-subtle full" type="submit">${icon('plus')} Abwesenheit hinzufügen</button>
      </form>` : ''}
    </div><p class="fine-print">Zeitangaben in Europe/Berlin. Änderungen werden nach dem Speichern übernommen. Bestehende Zeiten können entfernt und neu angelegt werden.</p><p class="form-error" role="alert"></p>`);
}
function teamBreakRow(index, pause = {}) {
  return `<fieldset class="team-break-row"><legend>Tägliche Pause</legend><div class="form-grid"><label>Von<input name="start-${index}" type="time" value="${esc(pause.start)}" required></label><label>Bis<input name="end-${index}" type="time" value="${esc(pause.end)}" required></label></div><button type="button" class="text-button danger" data-action="remove-team-break">Pause entfernen</button></fieldset>`;
}
async function openTeamBreaks() {
  const revision = openModal(`<h2 id="modal-title">Tägliche Pausen</h2>${loadingMessage('Pausen werden geladen …')}`);
  try {
    const result = await api.dailyBreaks();
    if (revision !== modalRevision || !$('#modal').open) return;
    dailyBreakRevision = result.revision;
    nextBreakIndex = result.breaks.length;
    openModal(`<h2 id="modal-title">Pausen für alle Mitarbeitenden</h2><p>Diese Uhrzeiten gelten jeden Tag für alle Mitarbeitenden – unabhängig vom Datum. Bereits gebuchte Termine bleiben bestehen.</p><form id="team-breaks-form"><div id="team-break-rows">${result.breaks.map((pause,index)=>teamBreakRow(index,pause)).join('')}</div><button type="button" class="btn btn-subtle" data-action="add-team-break">${icon('plus')} Pause hinzufügen</button><p class="fine-print">Uhrzeiten in Europe/Berlin. Entferne alle Zeilen und speichere, um die täglichen Pausen aufzuheben.</p><p class="form-error" role="alert"></p><button type="submit" class="btn btn-primary">Pausen für alle speichern</button></form>`);
  } catch (error) {
    if (revision === modalRevision) openModal(`<h2 id="modal-title">Pausen nicht geladen</h2>${errorBanner(error.message,'team-breaks')}`);
  }
}

function contactModal() {
  openModal('<span class="eyebrow">PERSÖNLICH FÜR DICH DA</span><h2 id="modal-title">Eine Frage vor deinem Termin?</h2><p>Bitte nutze die dir bekannten Kontaktmöglichkeiten des Unternehmens. Das Online-Kontaktformular ist noch nicht verfügbar.</p>');
}
function downloadCalendar() {
  if (!completedBooking) return;
  const url = URL.createObjectURL(new Blob([calendarFile(completedBooking)], {type:'text/calendar;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url; link.download = `envion-termin-${completedBooking.termin_id}.ics`;
  link.click(); setTimeout(() => URL.revokeObjectURL(url),1000);
}

async function submitBooking(payload) {
  if (submitting || completedBooking || bookingOutcomeUnknown) return;
  const contact = customerPayload(payload);
  booking.details = contact;
  bookingError = '';
  if (!readySlot()) { booking.step = 2; bookingError = 'Bitte lade die Zeiten neu und wähle einen verfügbaren Termin.'; render(); return; }
  const selection = {...booking};
  const serviceName = getService(booking.service)?.name || 'Termin';
  const memberName = selectedMember()?.name || 'Ansprechperson';
  let phase = 'customer';
  submitting = true;
  render();
  try {
    // Only reuse the newly created contact within this exact in-memory booking attempt.
    // Never look up an existing customer by an unverified email address.
    if (!bookingCustomer || bookingCustomer.name !== contact.name || bookingCustomer.email !== contact.email) {
      bookingCustomer = null;
      const created = await api.createCustomer(contact);
      if (!positiveId(created?.id)) throw new Error('Die Kontaktdaten konnten nicht eindeutig gespeichert werden. Es wurde noch kein Termin gebucht.');
      bookingCustomer = {id:created.id, ...contact};
    }
    const requestBody = bookingPayload(selection, bookingCustomer.id);
    phase = 'booking';
    pendingMarker(true);
    const response = await api.book(requestBody);
    const confirmed = confirmationFromResponse(response, requestBody);
    completedBooking = { ...confirmed, service_name: serviceName, member_name: memberName, customer_name:contact.name };
    state.appointments.loaded = false;
    pendingMarker(false);
    bookingOutcomeUnknown = false;
    booking.start = '';
    submitting = false;
    await loadSlots();
    toast(`Termin ${confirmed.termin_id} wurde gebucht.`);
  } catch (error) {
    if (phase === 'customer') {
      bookingError = `${error.message} Es wurde noch keine Terminbuchung angefragt.`;
    } else if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
      pendingMarker(false);
      bookingError = error.message;
      if (error.status === 409) {
        const contactMissing = error.message.startsWith('Die Kontaktdaten');
        if (contactMissing) bookingCustomer = null;
        booking.step = contactMissing ? 3 : 2;
        await loadSlots({keepSelection:contactMissing});
        bookingError = contactMissing ? error.message : `${error.message} Bitte wähle eine verfügbare Zeit.`;
      }
    } else {
      bookingOutcomeUnknown = true;
      bookingError = 'Es wurde keine eindeutige Buchungsbestätigung empfangen. Bitte den Buchungsstatus prüfen lassen.';
    }
  } finally {
    submitting = false;
    render();
  }
}

async function action(button) {
  const name = button.dataset.action, id = Number(button.dataset.id), value = button.dataset.value;
  const memberId = Number(button.dataset.member);
  if (name === 'home-week') { homeWeek = addDays(homeWeek,Number(value)); updateHomeCalendar(); return; }
  if (name === 'home-today') { homeWeek = weekMonday(); calendarDay = dayKey(); updateHomeCalendar(); return; }
  if (name === 'unlock-setup-day') { button.closest('.setup-day').querySelectorAll('input[type=time]').forEach(input=>input.readOnly=false); return; }
  if (name === 'team-breaks') return openTeamBreaks();
  if (name === 'remove-team-break') { button.closest('.team-break-row').remove(); return; }
  if (name === 'add-team-break') {
    const container = $('#team-break-rows');
    container.insertAdjacentHTML('beforeend', teamBreakRow(nextBreakIndex++)); return;
  }
  if (name === 'edit-hours') {
    hoursEdit = planHours.find(row=>row.id===id);
    if (!hoursEdit) throw new Error('Bitte lade die Arbeitszeiten erneut.');
    openModal(`<h2 id="modal-title">${weekdayNames[hoursEdit.wochentag-1]} bearbeiten</h2><form id="edit-hours-form" data-id="${id}" data-member="${memberId}"><label>Beginn<input name="startzeit" type="time" value="${esc(hoursEdit.startzeit.slice(0,5))}" required></label><label>Ende<input name="endzeit" type="time" value="${esc(hoursEdit.endzeit.slice(0,5))}" required></label><p class="fine-print">Nur dieser Zeitblock wird geändert. Die bisherige Zeit wird entfernt und durch die neue ersetzt.</p><p class="form-error" role="alert"></p><button class="btn btn-primary" type="submit">Änderung speichern</button><button class="btn btn-subtle" type="button" data-action="member-plan" data-id="${memberId}">Zurück</button></form>`); return;
  }
  if (employeeSetup?.saving) { toast('Bitte warte, bis die laufende Einrichtung gespeichert wurde.'); return; }
  if (name === 'close-modal') return closeModal();
  if (name === 'menu') { const expanded = $('#sidebar').classList.toggle('open'); button.setAttribute('aria-expanded',String(expanded)); return; }
  if (submitting && !['contact', 'privacy'].includes(name)) { toast('Bitte warte, bis die Buchung abgeschlossen ist.'); return; }
  if (name === 'contact') return contactModal();
  if (name === 'privacy') return openModal('<span class="eyebrow">DEINE BUCHUNG</span><h2 id="modal-title">Hinweise zur Buchung</h2><p>Dein Name, deine E-Mail-Adresse, die gewählte Leistung, Ansprechperson und Startzeit werden beim Buchen an das System des Unternehmens übermittelt und dort gespeichert.</p><p>Das Frontend speichert keine Kundendaten oder Buchungslisten im Local Storage. Im aktuellen Tab wird lediglich vermerkt, ob eine Buchungsanfrage noch kein eindeutiges Ergebnis hat.</p><p>Nach erfolgreicher Buchung erhältst du hier eine Buchungsnummer und kannst eine Kalenderdatei herunterladen. Es wird keine Bestätigungs-E-Mail versendet.</p><div class="info-box">Die unternehmensbezogene Datenschutzerklärung und das Impressum sind noch zu ergänzen. Diese Funktionshinweise ersetzen sie nicht.</div>');
  if (name === 'reload') {
    await loadCatalog(true);
    if (location.hash.startsWith('#book') && !submitting && !completedBooking) {
      if (!getService(booking.service)) { booking = freshBooking(); render(); }
      else if (booking.step > 1) { booking.step = 2; await loadMembers(); }
    }
    return;
  }
  if (name === 'edit-service') return serviceEditor(id);
  if (name === 'setup-member') return startEmployeeSetup();
  if (name === 'setup-back') { captureSetupStep(Object.fromEntries(new FormData($('#setup-form'))),false); employeeSetup.step--; renderEmployeeSetup(); return; }
  if (name === 'setup-add-absence') { captureSetupAbsence(Object.fromEntries(new FormData($('#setup-form')))); renderEmployeeSetup(); return; }
  if (name === 'setup-remove-absence') { employeeSetup.absences.splice(id,1); renderEmployeeSetup(); return; }
  if (name === 'setup-correct') { employeeSetup.halted=false; employeeSetup.step=1; employeeSetup.error=''; renderEmployeeSetup(); return; }
  if (name === 'edit-member') return id ? memberEditor(id) : startEmployeeSetup();
  if (name === 'member-plan') { if (!state.services.loaded) await loadResource('services',true); return memberPlan(id); }
  if (name === 'delete-appointment') {
    const appointment = state.appointments.items.find(item => item.id === id);
    if (!appointment) return;
    return openModal(`<h2 id="modal-title">Termin endgültig löschen?</h2><p>Termin Nr. ${id} für ${esc(appointment.kunde_name || 'Kunde #' + appointment.kunde_id)} am ${dateLabel(appointment.start_at.slice(0,10),{year:'numeric'})} um ${clockLabel(appointment.start_at)} Uhr wird dauerhaft gelöscht. Diese Aktion kann nicht rückgängig gemacht werden.</p><div class="dialog-actions"><button class="btn btn-subtle" data-action="close-modal">Abbrechen</button><button class="btn btn-danger" data-action="confirm-delete-appointment" data-id="${id}">Endgültig löschen</button></div>`);
  }
  if (name === 'delete-service') {
    const service = getService(id);
    return openModal(`<h2 id="modal-title">Leistung entfernen?</h2><p>„${esc(service?.name)}“ wird aus deinem Angebot entfernt. Das System prüft, ob bestehende Zuordnungen oder Buchungen das Entfernen verhindern.</p><button class="btn btn-danger full" data-action="confirm-delete-service" data-id="${id}">Leistung entfernen</button>`);
  }
  if (name === 'deactivate-member') return openModal(`<h2 id="modal-title">Teammitglied deaktivieren?</h2><p>${esc(getMember(id)?.name)} wird für neue Buchungen nicht mehr angeboten. Bestehende Daten bleiben erhalten.</p><button class="btn btn-danger full" data-action="confirm-deactivate" data-id="${id}">Deaktivieren</button>`);
  if (name === 'delete-hours' || name === 'delete-absence') return openModal(`<h2 id="modal-title">${name === 'delete-hours' ? 'Arbeitszeit' : 'Abwesenheit'} entfernen?</h2><p>Die Änderung beeinflusst die verfügbaren Startzeiten für neue Buchungen.</p><div class="dialog-actions"><button class="btn btn-subtle" data-action="member-plan" data-id="${memberId}">Zurück</button><button class="btn btn-danger" data-action="confirm-${name}" data-id="${id}" data-member="${memberId}">Entfernen</button></div>`);
  if (name.startsWith('confirm-')) {
    const revision = modalRevision;
    if (name === 'confirm-delete-appointment') {
      await api.deleteAppointment(id);
      state.appointments.items = state.appointments.items.filter(item => item.id !== id);
      await loadResource('appointments',true);
    } else if (name === 'confirm-delete-service') {
      await api.deleteService(id);
      await loadResource('services',true);
    } else if (name === 'confirm-deactivate') {
      await api.deactivateMember(id);
      await loadResource('team',true);
    } else if (name === 'confirm-delete-hours') await api.deleteHours(id);
    else if (name === 'confirm-delete-absence') await api.deleteAbsence(id);
    else return;
    invalidateBooking();
    if (revision === modalRevision) {
      if (memberId) await memberPlan(memberId); else closeModal();
    }
    render(); toast('Änderung gespeichert.'); return;
  }
  if (submitting) return;
  if (name === 'select-service') {
    if (!getService(id)) return;
    invalidateBooking(); booking.service = id; booking.step = 1; bookingError = ''; render(); return;
  }
  if (name === 'select-member') {
    if (!members.items.some(member => member.id === id)) return;
    booking.member = id; bookingError = ''; return loadSlots();
  }
  if (name === 'select-day') { booking.day = value; bookingError = ''; return loadSlots(); }
  if (name === 'select-time') {
    if (!slots.loading && slots.key === slotKey(booking) && slots.items.includes(value)) { booking.start = value; bookingError = ''; render(); }
    return;
  }
  if (name === 'week') {
    const next = addDays(booking.weekStart || booking.day,Number(value));
    booking.weekStart = next < weekMonday(dayKey()) ? weekMonday(dayKey()) : next;
    booking.day = booking.weekStart < dayKey() ? dayKey() : booking.weekStart; bookingError = ''; return loadSlots();
  }
  if (name === 'retry-members') return loadMembers();
  if (name === 'retry-slots') return loadSlots({keepSelection:true});
  if (name === 'booking-next') {
    if (booking.step === 1 && getService(booking.service)) { booking.step = 2; await loadMembers(); }
    else if (booking.step === 2 && readySlot()) { booking.step = 3; render(); }
    $('.booking-panel')?.scrollIntoView({behavior:'smooth',block:'start'}); return;
  }
  if (name === 'booking-back') { captureBookingDraft(); booking.step = Math.max(1,booking.step - 1); render(); return; }
  if (name === 'download-calendar') return downloadCalendar();
  if (name === 'new-booking') {
    completedBooking = null; bookingCustomer = null; bookingError = '';
    booking.details = {}; booking.step = 2;
    return loadMembers();
  }
  if (name === 'review-unknown') return openModal('<h2 id="modal-title">Buchungsstatus geprüft?</h2><p>Bitte starte nur eine neue Buchung, wenn das Unternehmen bestätigt hat, dass die vorherige Anfrage nicht gespeichert wurde. Ein Neuladen der freien Zeiten allein ist keine Bestätigung.</p><button class="btn btn-primary full" data-action="acknowledge-unknown">Keine Buchung gespeichert – neu beginnen</button>');
  if (name === 'acknowledge-unknown') {
    bookingOutcomeUnknown = false; pendingMarker(false); closeModal();
    bookingError = ''; booking.step = 2; return loadMembers();
  }
}
document.addEventListener('click', async event => {
  const button = event.target.closest('[data-action]');
  if (!button || button.disabled || button.dataset.busy === 'true') return;
  const revision = modalRevision;
  button.dataset.busy = 'true'; button.disabled = true;
  try { await action(button); }
  catch (error) {
    if ($('#modal').open && revision === modalRevision) modalError(error); else toast(error.message);
  } finally {
    if (button.isConnected) { button.dataset.busy = 'false'; button.disabled = false; }
  }
});
document.addEventListener('change', async event => {
  const target = event.target;
  if (target.dataset.weekTime) { document.querySelectorAll(`#setup-form input[name^="${target.dataset.weekTime}-"]`).forEach(input=>input.value=target.value); }
  if (target.id === 'booking-date') {
    if (submitting || !target.validity.valid || !target.value) return;
    booking.day = target.value; booking.weekStart = weekMonday(target.value); bookingError = '';
    await loadSlots();
  }
  if (target.dataset.assignment) {
    if (assignmentBusy) { target.checked=!target.checked; return; }
    const service=Number(target.dataset.assignment), member=Number(target.dataset.member);
    const checked=target.checked, revision=modalRevision;
    assignmentBusy=true;
    document.querySelectorAll?.('#modal [data-assignment]').forEach(input=>input.disabled=true);
    try {
      if (checked) await api.assignService(member,service); else await api.unassignService(member,service);
      toast('Zuordnung gespeichert.');
    } catch(error) { toast(error.message); }
    finally {
      invalidateBooking();
      if (revision===modalRevision && $('#modal').open) await memberPlan(member);
      assignmentBusy=false;
    }
  }
});
document.addEventListener('submit', async event => {
  event.preventDefault();
  const form = event.target;
  if (form.dataset.busy === 'true' || form.dataset.halted === 'true' || !form.reportValidity()) return;
  const payload = Object.fromEntries(new FormData(form));
  const id = Number(form.dataset.id), memberId = Number(form.dataset.member);
  const revision = modalRevision;
  const button = $('button[type=submit]',form), errors = $('.form-error',form);
  if (errors) errors.textContent = '';
  form.dataset.busy = 'true';
  if (button) button.disabled = true;
  try {
    if (form.id === 'welcome-form') {
      welcomeName = String(payload.username || '').trim();
      if (!welcomeName || welcomeName.length > 100) throw new Error('Bitte gib deinen Nutzernamen ein.');
      location.hash = '#admin/overview';
      toast(`Willkommen bei envion Booking, ${welcomeName}!`);
      $('#toast').classList.add('welcome-toast');
      setTimeout(()=>$('#toast').classList.remove('welcome-toast'),800);
      return;
    }
    if (form.id === 'booking-form') { await submitBooking(payload); return; }
    if (form.id === 'setup-form') {
      captureSetupStep(payload);
      if (employeeSetup.step===4) captureSetupAbsence(payload);
      if (employeeSetup.step<5) { employeeSetup.step++; renderEmployeeSetup(); } else await saveEmployeeSetup();
      return;
    }
    if (submitting) throw new Error('Bitte warte, bis die laufende Buchung abgeschlossen ist.');
    if (form.id === 'service-form') {
      const record = {name:payload.name.trim(),preis:payload.preis,dauer_minuten:Number(payload.dauer_minuten)};
      if (!record.name) throw new Error('Bitte gib einen Namen für die Leistung ein.');
      await api.saveService(record,id);
      await loadResource('services',true);
    } else if (form.id === 'member-form') {
      const record = {name:payload.name.trim(),email:payload.email.trim() || null,...(id ? {aktiv:payload.aktiv === 'on'} : {})};
      if (!record.name) throw new Error('Bitte gib einen Namen ein.');
      await api.saveMember(record,id);
      await loadResource('team',true);
    } else if (form.id === 'team-breaks-form') {
      const pauses = Object.keys(payload).filter(key=>key.startsWith('start-')).map(key=>({start:payload[key],end:payload[key.replace('start-','end-')]}));
      const result = await api.saveDailyBreaks({breaks:pauses,revision:dailyBreakRevision});
      dailyBreakRevision = result.revision;
    } else if (form.id === 'edit-hours-form') {
      if (!hoursEdit || hoursEdit.id !== id) throw new Error('Bitte öffne die Arbeitszeit erneut.');
      const record = {mitarbeiter_id:memberId,wochentag:hoursEdit.wochentag,startzeit:withSeconds(payload.startzeit),endzeit:withSeconds(payload.endzeit)};
      if (!record.startzeit || !record.endzeit || record.startzeit >= record.endzeit) throw new Error('Das Ende muss nach dem Beginn liegen.');
      if (planHours.some(row=>row.id!==id && row.wochentag===record.wochentag && record.startzeit<row.endzeit && record.endzeit>row.startzeit)) throw new Error('Diese Zeit überschneidet sich mit einer vorhandenen Arbeitszeit.');
      let removed = false;
      try { await api.deleteHours(id); removed = true; await api.saveHours(record); }
      catch (error) {
        form.dataset.halted = 'true'; invalidateBooking();
        throw new Error(`${removed ? 'Die bisherige Zeit wurde entfernt; die neue Zeit konnte nicht bestätigt werden.' : 'Das Entfernen konnte nicht bestätigt werden.'} ${error.message} Bitte über „Zurück“ den gespeicherten Stand prüfen.`);
      }
    } else if (form.id === 'hours-form') {
      const record = {mitarbeiter_id:memberId,wochentag:Number(payload.wochentag),startzeit:withSeconds(payload.startzeit),endzeit:withSeconds(payload.endzeit)};
      if (!record.startzeit || !record.endzeit || record.startzeit >= record.endzeit) throw new Error('Das Ende muss nach dem Beginn liegen.');
      if (planHours.some(row=>(payload.ganze_woche === 'on' || row.wochentag===record.wochentag) && record.startzeit<row.endzeit && record.endzeit>row.startzeit)) throw new Error('Die Zeit überschneidet sich mit vorhandenen Arbeitszeiten. Bitte ändere den jeweiligen Tag über den Stift.');
      if (payload.ganze_woche === 'on') {
        let saved = 0;
        try { for (let day=1; day<=7; day++) { await api.saveHours({...record,wochentag:day}); saved++; } }
        catch (error) { form.dataset.halted = 'true'; invalidateBooking(); throw new Error(`${saved} von 7 Tagen gespeichert. ${error.message} Bitte schließe den Dialog und lade die Arbeitszeiten erneut, bevor du weitere Zeiten anlegst.`); }
      } else await api.saveHours(record);
    } else if (form.id === 'absence-form') {
      const record = {mitarbeiter_id:memberId,start_at:withSeconds(payload.start_at),ende_at:withSeconds(payload.ende_at),grund:payload.art === 'Pause' ? `Pause${payload.grund.trim() ? ': '+payload.grund.trim() : ''}` : payload.grund.trim() || null};
      if (record.start_at >= record.ende_at) throw new Error('Das Ende muss nach dem Beginn liegen.');
      await api.saveAbsence(record);
    } else return;
    invalidateBooking();
    if (revision === modalRevision) {
      if (memberId) await memberPlan(memberId);
      else if (form.id==='member-form' && id && state.team.loaded) await memberPlan(id);
      else closeModal();
    }
    render(); toast('Änderung gespeichert.');
  } catch (error) {
    if (errors?.isConnected) errors.textContent = error.message;
    else if ($('#modal').open && revision === modalRevision) modalError(error);
    else toast(error.message);
  } finally {
    if (form.isConnected) form.dataset.busy = 'false';
    if (button?.isConnected) button.disabled = form.dataset.halted === 'true';
  }
});
document.addEventListener('cancel',event=>{ if(employeeSetup?.saving) event.preventDefault(); },true);
window.addEventListener('hashchange', navigate);
window.addEventListener('focus',refreshOnReturn);
document.addEventListener('visibilitychange',refreshOnReturn);
window.addEventListener('beforeunload', event => {
  if (submitting || employeeSetup?.saving) { event.preventDefault(); event.returnValue = ''; }
});
navigate();
scheduleCalendarCheck();
