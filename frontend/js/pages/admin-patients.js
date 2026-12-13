import { api } from '../api.js';
import { h, icon, avatar, pageHeader, table, toast, activeBadge, fmtDate, debounce, loader, errorBox, PREFERRED_CHANNEL_LABELS, confirmDialog, setChildren, openModal, readForm, button } from '../ui.js';

export default async function adminPatients() {
  const holder = h('div', {});
  const counter = h('span', { class: 'muted' });
  let q = '';

  async function toggle(p) {
    if (p.is_active) {
      const ok = await confirmDialog({ title: 'Block patient', message: `Block ${p.full_name}? The patient will not be able to sign in or book appointments.`, confirmText: 'Block', danger: true });
      if (!ok) return;
    }
    try {
      await api.patch(`/admin/patients/${p.id}`, { is_active: !p.is_active });
      toast(p.is_active ? 'Patient blocked' : 'Patient unblocked', 'info');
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
      input('Full name', 'full_name', p?.full_name, { required: true, placeholder: 'First name Last name' }),
      h('div', { class: 'form-grid' },
        input('E-mail', 'email', p?.email, { type: 'email', required: true }),
        input('Phone', 'phone', p?.phone, { type: 'tel', required: true, placeholder: '+380 67 123 45 67' })),
      h('div', { class: 'form-grid' },
        input('Date of birth', 'birth_date', p?.birth_date, { type: 'date' }),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Reminder channel'), channel)),
      p ? null : h('p', { class: 'muted small' }, 'A password will be generated automatically. Give it to the patient so they can sign in to their account.'));
    openModal({
      title: p ? `Editing: ${p.full_name}` : 'New patient',
      body: form,
      actions: [
        { label: 'Cancel', variant: 'btn-ghost' },
        {
          label: 'Save',
          onClick: async () => {
            const data = readForm(form);
            if (!data.full_name || !data.email || !data.phone) { toast('Fill in the full name, e-mail and phone', 'error'); return false; }
            try {
              if (p) {
                await api.put(`/admin/patients/${p.id}`, data);
                toast('Patient details saved');
              } else {
                const created = await api.post('/admin/patients', data);
                toast(`Patient registered. Temporary password: ${created.temporary_password}`, 'success', 12000);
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
      counter.textContent = `Found: ${items.length}`;
      setChildren(holder, table([
        { title: 'Patient', render: (p) => h('div', { class: 'person' }, avatar(p.full_name, 'sm'), h('div', {}, h('b', {}, p.full_name), h('div', { class: 'muted small' }, p.email))) },
        { title: 'Contacts', render: (p) => h('div', {}, h('div', { class: 'nowrap' }, p.phone || '—'), h('div', { class: 'muted small' }, `Reminders: ${PREFERRED_CHANNEL_LABELS[p.preferred_channel] || '—'}`)) },
        { title: 'Born', class: 'nowrap', render: (p) => fmtDate(p.birth_date) },
        { title: 'Registered', class: 'nowrap', render: (p) => fmtDate(p.created_at) },
        { title: 'Status', render: (p) => activeBadge(p.is_active) },
        {
          title: '', class: 'col-actions', render: (p) => h('div', { class: 'actions end' },
            h('button', { type: 'button', class: 'icon-btn', title: 'Edit', onclick: () => edit(p) }, icon('edit', 17)),
            h('button', { type: 'button', class: `btn btn-sm ${p.is_active ? 'btn-outline-danger' : 'btn-outline'}`, onclick: () => toggle(p) },
              icon(p.is_active ? 'x' : 'check', 15), p.is_active ? 'Block' : 'Unblock')),
        },
      ], items, { empty: 'No patients found', emptyIcon: 'users', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  const search = h('input', { type: 'search', class: 'input', placeholder: 'Search by name, email or phone', oninput: debounce(() => { q = search.value.trim(); load(); }, 300) });
  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Patients', 'Patients registered at the clinic', button('Add patient', { onclick: () => edit() }, 'plus')),
    h('section', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search), counter),
      holder));
}
