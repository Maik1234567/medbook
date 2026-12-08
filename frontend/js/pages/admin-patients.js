// Адмін: пацієнти — пошук, реєстрація від імені реєстратури, редагування, блокування/розблокування.
import { api } from '../api.js';
import { h, icon, avatar, pageHeader, table, toast, activeBadge, fmtDate, debounce, loader, errorBox, PREFERRED_CHANNEL_LABELS, confirmDialog, setChildren, openModal, readForm, button } from '../ui.js';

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

  function input(label, name, value, attrs = {}) {
    return h('label', { class: 'field' }, h('span', { class: 'field-label' }, label),
      h('input', { class: 'input', name, value: value || '', ...attrs }));
  }

  function edit(p = null) {
    const channel = h('select', { class: 'input', name: 'preferred_channel' },
      Object.entries(PREFERRED_CHANNEL_LABELS).map(([value, label]) =>
        h('option', { value, selected: (p?.preferred_channel || 'sms') === value }, label)));
    const form = h('form', { class: 'stack' },
      input('ПІБ', 'full_name', p?.full_name, { required: true, placeholder: 'Прізвище Ім\'я По батькові' }),
      h('div', { class: 'form-grid' },
        input('E-mail', 'email', p?.email, { type: 'email', required: true }),
        input('Телефон', 'phone', p?.phone, { type: 'tel', required: true, placeholder: '+380 67 123 45 67' })),
      h('div', { class: 'form-grid' },
        input('Дата народження', 'birth_date', p?.birth_date, { type: 'date' }),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Канал нагадувань'), channel)),
      p ? null : h('p', { class: 'muted small' }, 'Пароль буде згенеровано автоматично — повідомте його пацієнту, щоб він міг увійти в кабінет.'));
    openModal({
      title: p ? `Редагування: ${p.full_name}` : 'Новий пацієнт',
      body: form,
      actions: [
        { label: 'Скасувати', variant: 'btn-ghost' },
        {
          label: 'Зберегти',
          onClick: async () => {
            const data = readForm(form);
            if (!data.full_name || !data.email || !data.phone) { toast('Заповніть ПІБ, e-mail і телефон', 'error'); return false; }
            try {
              if (p) {
                await api.put(`/admin/patients/${p.id}`, data);
                toast('Дані пацієнта збережено');
              } else {
                const created = await api.post('/admin/patients', data);
                toast(`Пацієнта зареєстровано. Тимчасовий пароль: ${created.temporary_password}`, 'success', 12000);
              }
              load();
              return true;
            } catch (e) {
              toast(e.message, 'error');
              return false;
            }
          },
        },
      ],
    });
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
          title: '', class: 'col-actions', render: (p) => h('div', { class: 'actions end' },
            h('button', { type: 'button', class: 'icon-btn', title: 'Редагувати', onclick: () => edit(p) }, icon('edit', 17)),
            h('button', { type: 'button', class: `btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline'}`, onclick: () => toggle(p) },
              icon(p.is_active ? 'x' : 'check', 15), p.is_active ? 'Заблокувати' : 'Розблокувати')),
        },
      ], items, { empty: 'Пацієнтів не знайдено', emptyIcon: 'users', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  const search = h('input', { type: 'search', class: 'input', placeholder: 'Пошук за ПІБ, email або телефоном', oninput: debounce(() => { q = search.value.trim(); load(); }, 300) });
  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Пацієнти', 'Зареєстровані пацієнти клініки', button('Додати пацієнта', { onclick: () => edit() }, 'plus')),
    h('section', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), counter),
      holder));
}
