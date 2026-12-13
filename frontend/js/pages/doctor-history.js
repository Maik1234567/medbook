import { api } from '../api.js';
import { h, icon, pageHeader, table, statusBadge, fmtDate, fmtTime, debounce, STATUS_LABELS, setChildren } from '../ui.js';

export default async function doctorHistory() {
  const items = (await api.get('/me/appointments', { scope: 'past' }))
    .sort((a, b) => b.starts_at.localeCompare(a.starts_at));
  const state = { status: '', q: '' };
  const holder = h('div', {});

  const statusSelect = h('select', { class: 'input', onchange: () => { state.status = statusSelect.value; render(); } },
    h('option', { value: '' }, 'All statuses'),
    ['completed', 'no_show', 'cancelled', 'scheduled', 'confirmed'].map((s) => h('option', { value: s }, STATUS_LABELS[s])));
  const search = h('input', { type: 'search', class: 'input', placeholder: 'Search patient', oninput: debounce(() => { state.q = search.value.trim().toLowerCase(); render(); }, 200) });

  function render() {
    const rows = items.filter((a) => (!state.status || a.status === state.status)
      && (!state.q || (a.patient_name || '').toLowerCase().includes(state.q)));
    setChildren(holder, table([
      { title: 'Date', class: 'nowrap', render: (a) => h('b', {}, fmtDate(a.starts_at)) },
      { title: 'Time', class: 'nowrap', render: (a) => `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}` },
      { title: 'Patient', render: (a) => h('div', {}, h('div', {}, a.patient_name), h('div', { class: 'muted small' }, a.patient_phone || '')) },
      { title: 'Complaints', render: (a) => h('span', { class: 'clamp-2' }, a.reason || '—') },
      { title: 'Status', render: (a) => statusBadge(a.status) },
      { title: 'Conclusion', class: 'col-wide', render: (a) => h('span', { class: 'clamp-2' }, a.doctor_notes || '—') },
    ], rows, { empty: 'No appointments found', emptyIcon: 'list', pageSize: 25 }));
  }
  render();

  const done = items.filter((a) => a.status === 'completed').length;
  return h('div', { class: 'container page' },
    pageHeader('Appointment history', `Total in history: ${items.length}, completed: ${done}`),
    h('div', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), statusSelect),
      holder));
}
