import { api } from '../api.js';
import { h, icon, pageHeader, table, fmtDateTime, EVENT_LABELS, debounce, setChildren } from '../ui.js';

function compactPayload(payload) {
  if (payload === null || payload === undefined) return '—';
  if (typeof payload === 'string') {
    try { return JSON.stringify(JSON.parse(payload)); } catch { return payload; }
  }
  return JSON.stringify(payload);
}

function payloadView(payload) {
  let data = payload;
  if (typeof data === 'string') {
    try { data = JSON.parse(data); } catch { return h('code', { class: 'payload' }, data); }
  }
  if (!data || typeof data !== 'object') return h('span', { class: 'muted' }, '—');
  return h('div', { class: 'kv' }, Object.entries(data).map(([k, v]) => h('span', { class: 'kv-item' },
    h('span', { class: 'kv-k' }, k), h('span', { class: 'kv-v' }, typeof v === 'object' ? JSON.stringify(v) : String(v)))));
}

export default async function adminAudit() {
  const items = await api.get('/admin/audit-log');
  const holder = h('div', {});
  let q = '';
  let event = '';
  const events = [...new Set(items.map((i) => i.event))].sort();

  function render() {
    const rows = items.filter((i) => (!event || i.event === event) && (!q || compactPayload(i.payload).toLowerCase().includes(q)));
    setChildren(holder, table([
      { title: '#', class: 'num muted', render: (i) => i.id },
      { title: 'Time', render: (i) => h('span', { class: 'nowrap' }, fmtDateTime(i.created_at)) },
      { title: 'Event', render: (i) => h('span', { class: 'chip chip-event' }, EVENT_LABELS[i.event] || i.event) },
      { title: 'Technical name', render: (i) => h('code', { class: 'muted' }, i.event) },
      { title: 'Event data', class: 'col-wide', render: (i) => payloadView(i.payload) },
    ], rows, { empty: 'No events found', emptyIcon: 'activity', pageSize: 25 }));
  }

  const eventSel = h('select', { class: 'input', onchange: () => { event = eventSel.value; render(); } },
    h('option', { value: '' }, 'All events'), events.map((e) => h('option', { value: e }, EVENT_LABELS[e] || e)));
  const search = h('input', { type: 'search', class: 'input', placeholder: 'Search event data', oninput: debounce(() => { q = search.value.trim().toLowerCase(); render(); }, 200) });
  render();

  return h('div', { class: 'stack-lg' },
    pageHeader('Event log', 'All domain events in the system: bookings, cancellations, reminders, registrations (latest 300)'),
    h('section', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), eventSel),
      holder));
}
