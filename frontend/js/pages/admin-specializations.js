import { api } from '../api.js';
import { h, icon, pageHeader, table, openModal, confirmDialog, toast, button, readForm } from '../ui.js';

export default async function adminSpecializations({ navigate }) {
  const items = await api.get('/admin/specializations');
  const reload = () => navigate('/admin/specializations');

  function edit(spec = null) {
    const form = h('form', { class: 'stack' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Name'), h('input', { class: 'input', name: 'name', required: true, value: spec?.name || '', placeholder: 'For example: Cardiologist' })),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Description'), h('textarea', { class: 'input', name: 'description', rows: 3, value: spec?.description || '' })));
    openModal({
      title: spec ? 'Edit specialization' : 'New specialization',
      body: form,
      actions: [
        { label: 'Cancel', variant: 'btn-ghost' },
        {
          label: 'Save',
          onClick: async () => {
            const data = readForm(form);
            if (!data.name) { toast('Enter a name', 'error'); return false; }
            try {
              const payload = { name: data.name, description: data.description || '' };
              if (spec) await api.put(`/admin/specializations/${spec.id}`, payload);
              else await api.post('/admin/specializations', payload);
              toast('Specialization saved');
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
    const ok = await confirmDialog({ title: 'Delete', message: `Delete the specialization "${spec.name}"?`, confirmText: 'Delete', danger: true });
    if (!ok) return;
    try {
      await api.delete(`/admin/specializations/${spec.id}`);
      toast('Specialization deleted', 'info');
      reload();
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  return h('div', { class: 'stack-lg' },
    pageHeader('Specializations', 'Areas of medical care that patients use to find doctors',
      button('Add specialization', { onclick: () => edit() }, 'plus')),
    h('section', { class: 'card' }, table([
      { title: 'Name', render: (s) => h('b', {}, s.name) },
      { title: 'Description', class: 'col-wide', render: (s) => h('span', { class: 'muted' }, s.description || '—') },
      { title: 'Doctors', class: 'num', render: (s) => s.doctors_count },
      {
        title: '', class: 'col-actions', render: (s) => h('div', { class: 'actions end' },
          h('button', { type: 'button', class: 'icon-btn', title: 'Edit', onclick: () => edit(s) }, icon('edit', 17)),
          h('button', { type: 'button', class: 'icon-btn danger', title: 'Delete', onclick: () => remove(s) }, icon('trash', 17))),
      },
    ], items, { empty: 'No specializations yet', emptyIcon: 'tag' })));
}
