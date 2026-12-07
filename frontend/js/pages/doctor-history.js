// Кабінет лікаря: історія прийомів з фільтром за статусом і пошуком пацієнта.
import { api } from '../api.js';
import { h, icon, pageHeader, table, statusBadge, fmtDate, fmtTime, debounce, STATUS_LABELS, setChildren } from '../ui.js';

export default async function doctorHistory() {
  const items = (await api.get('/me/appointments', { scope: 'past' }))
    .sort((a, b) => b.starts_at.localeCompare(a.starts_at));
  const state = { status: '', q: '' };
  const holder = h('div', {});

  const statusSelect = h('select', { class: 'input', onchange: () => { state.status = statusSelect.value; render(); } },
    h('option', { value: '' }, 'Усі статуси'),
    ['completed', 'no_show', 'cancelled', 'scheduled', 'confirmed'].map((s) => h('option', { value: s }, STATUS_LABELS[s])));
  const search = h('input', { type: 'search', class: 'input', placeholder: 'Пошук пацієнта', oninput: debounce(() => { state.q = search.value.trim().toLowerCase(); render(); }, 200) });

  function render() {
    const rows = items.filter((a) => (!state.status || a.status === state.status)
      && (!state.q || (a.patient_name || '').toLowerCase().includes(state.q)));
    setChildren(holder, table([
      { title: 'Дата', class: 'nowrap', render: (a) => h('b', {}, fmtDate(a.starts_at)) },
      { title: 'Час', class: 'nowrap', render: (a) => `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}` },
      { title: 'Пацієнт', render: (a) => h('div', {}, h('div', {}, a.patient_name), h('div', { class: 'muted small' }, a.patient_phone || '')) },
      { title: 'Скарги', render: (a) => h('span', { class: 'clamp-2' }, a.reason || '—') },
      { title: 'Статус', render: (a) => statusBadge(a.status) },
      { title: 'Висновок', class: 'col-wide', render: (a) => h('span', { class: 'clamp-2' }, a.doctor_notes || '—') },
    ], rows, { empty: 'Записів не знайдено', emptyIcon: 'list', pageSize: 25 }));
  }
  render();

  const done = items.filter((a) => a.status === 'completed').length;
  return h('div', { class: 'container page' },
    pageHeader('Історія прийомів', `Усього в історії: ${items.length}, з них відбулося: ${done}`),
    h('div', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), statusSelect),
      holder));
}
