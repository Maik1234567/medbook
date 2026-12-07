// Адмін: пацієнти — пошук і блокування/розблокування.
import { api } from '../api.js';
import { h, icon, avatar, pageHeader, table, toast, activeBadge, fmtDate, debounce, loader, errorBox, PREFERRED_CHANNEL_LABELS, confirmDialog, setChildren } from '../ui.js';

export default async function adminPatients() {
  const holder = h('div', {});
  const counter = h('span', { class: 'muted' });
  let q = '';

  async function toggle(p) {
    if (p.is_active) {
      const ok = await confirmDialog({ title: 'Блокування пацієнта', message: `Заблокувати ${p.full_name}? Пацієнт не зможе увійти та записуватися.`, confirmText: 'Заблокувати', danger: true });
      if (!ok) return;
    }
    try {
      await api.patch(`/admin/patients/${p.id}`, { is_active: !p.is_active });
      toast(p.is_active ? 'Пацієнта заблоковано' : 'Пацієнта розблоковано', 'info');
      load();
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  async function load() {
    setChildren(holder, loader());
    try {
      const items = await api.get('/admin/patients', { q });
      counter.textContent = `Знайдено: ${items.length}`;
      setChildren(holder, table([
        { title: 'Пацієнт', render: (p) => h('div', { class: 'person' }, avatar(p.full_name, 'sm'), h('div', {}, h('b', {}, p.full_name), h('div', { class: 'muted small' }, p.email))) },
        { title: 'Контакти', render: (p) => h('div', {}, h('div', { class: 'nowrap' }, p.phone || '—'), h('div', { class: 'muted small' }, `Нагадування: ${PREFERRED_CHANNEL_LABELS[p.preferred_channel] || '—'}`)) },
        { title: 'Народження', class: 'nowrap', render: (p) => fmtDate(p.birth_date) },
        { title: 'Реєстрація', class: 'nowrap', render: (p) => fmtDate(p.created_at) },
        { title: 'Статус', render: (p) => activeBadge(p.is_active) },
        {
          title: '', class: 'col-actions', render: (p) => h('button', { type: 'button', class: `btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline'}`, onclick: () => toggle(p) },
            icon(p.is_active ? 'x' : 'check', 15), p.is_active ? 'Заблокувати' : 'Розблокувати'),
        },
      ], items, { empty: 'Пацієнтів не знайдено', emptyIcon: 'users', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  const search = h('input', { type: 'search', class: 'input', placeholder: 'Пошук за ПІБ, email або телефоном', oninput: debounce(() => { q = search.value.trim(); load(); }, 300) });
  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Пацієнти', 'Зареєстровані користувачі системи'),
    h('section', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), counter),
      holder));
}
