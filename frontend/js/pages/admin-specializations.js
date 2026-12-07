// Адмін: довідник спеціалізацій (CRUD).
import { api } from '../api.js';
import { h, icon, pageHeader, table, openModal, confirmDialog, toast, button, readForm } from '../ui.js';

export default async function adminSpecializations({ navigate }) {
  const items = await api.get('/admin/specializations');
  const reload = () => navigate('/admin/specializations');

  function edit(spec = null) {
    const form = h('form', { class: 'stack' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Назва'), h('input', { class: 'input', name: 'name', required: true, value: spec?.name || '', placeholder: 'Наприклад: Кардіолог' })),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Опис'), h('textarea', { class: 'input', name: 'description', rows: 3, value: spec?.description || '' })));
    openModal({
      title: spec ? 'Редагування спеціалізації' : 'Нова спеціалізація',
      body: form,
      actions: [
        { label: 'Скасувати', variant: 'btn-ghost' },
        {
          label: 'Зберегти',
          onClick: async () => {
            const data = readForm(form);
            if (!data.name) { toast('Вкажіть назву', 'error'); return false; }
            try {
              const payload = { name: data.name, description: data.description || '' };
              if (spec) await api.put(`/admin/specializations/${spec.id}`, payload);
              else await api.post('/admin/specializations', payload);
              toast('Спеціалізацію збережено');
              reload();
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

  async function remove(spec) {
    const ok = await confirmDialog({ title: 'Видалення', message: `Видалити спеціалізацію «${spec.name}»?`, confirmText: 'Видалити', danger: true });
    if (!ok) return;
    try {
      await api.delete(`/admin/specializations/${spec.id}`);
      toast('Спеціалізацію видалено', 'info');
      reload();
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  return h('div', { class: 'stack-lg' },
    pageHeader('Спеціалізації', 'Напрями медичної допомоги, за якими пацієнти шукають лікарів',
      button('Додати спеціалізацію', { onclick: () => edit() }, 'plus')),
    h('section', { class: 'card' }, table([
      { title: 'Назва', render: (s) => h('b', {}, s.name) },
      { title: 'Опис', class: 'col-wide', render: (s) => h('span', { class: 'muted' }, s.description || '—') },
      { title: 'Лікарів', class: 'num', render: (s) => s.doctors_count },
      {
        title: '', class: 'col-actions', render: (s) => h('div', { class: 'actions end' },
          h('button', { type: 'button', class: 'icon-btn', title: 'Редагувати', onclick: () => edit(s) }, icon('edit', 17)),
          h('button', { type: 'button', class: 'icon-btn danger', title: 'Видалити', onclick: () => remove(s) }, icon('trash', 17))),
      },
    ], items, { empty: 'Спеціалізацій ще немає', emptyIcon: 'tag' })));
}
