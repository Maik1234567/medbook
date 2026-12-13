import { api } from '../api.js';
import {
  h, icon, avatar, pageHeader, table, openModal, confirmDialog, toast, button, readForm, activeBadge, WEEKDAYS, debounce, setChildren } from '../ui.js';
import { workingDaysChips, experienceText } from '../components.js';

function workingHoursEditor(initial = []) {
  const byDay = new Map(initial.map((w) => [w.weekday, w]));
  const rows = WEEKDAYS.map((day, i) => {
    const w = byDay.get(i);
    const enabled = h('input', { type: 'checkbox', checked: Boolean(w) });
    const start = h('input', { type: 'time', class: 'input input-time', value: w?.start || '09:00', step: 300 });
    const end = h('input', { type: 'time', class: 'input input-time', value: w?.end || '17:00', step: 300 });
    const sync = () => { start.disabled = !enabled.checked; end.disabled = !enabled.checked; row.classList.toggle('off', !enabled.checked); };
    enabled.addEventListener('change', sync);
    const row = h('div', { class: 'wh-row' }, h('label', { class: 'wh-day' }, enabled, day), start, h('span', { class: 'muted' }, '—'), end);
    sync();
    return { row, read: () => (enabled.checked ? { weekday: i, start: start.value, end: end.value } : null) };
  });
  return {
    el: h('div', { class: 'wh-editor' }, rows.map((r) => r.row)),
    value: () => rows.map((r) => r.read()).filter(Boolean),
  };
}

export default async function adminDoctors({ navigate }) {
  const [doctors, specs] = await Promise.all([api.get('/admin/doctors'), api.get('/admin/specializations')]);
  const reload = () => navigate('/admin/doctors');
  const holder = h('div', {});
  let query = '';

  function openEditor(doctor = null) {
    const isNew = !doctor;
    const hours = workingHoursEditor(doctor?.working_hours || [
      { weekday: 0, start: '09:00', end: '15:00' }, { weekday: 1, start: '09:00', end: '15:00' }, { weekday: 2, start: '09:00', end: '15:00' },
      { weekday: 3, start: '09:00', end: '15:00' }, { weekday: 4, start: '09:00', end: '15:00' },
    ]);
    const specSelect = h('select', { class: 'input', name: 'specialization_id', required: true },
      specs.map((s) => h('option', { value: String(s.id) }, s.name)));
    if (doctor) specSelect.value = String(doctor.specialization_id);

    const form = h('form', { class: 'stack' },
      h('div', { class: 'form-grid' },
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Full name'), h('input', { class: 'input', name: 'full_name', required: true, value: doctor?.full_name || '' })),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Specialization'), specSelect)),
      h('div', { class: 'form-grid' },
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Email (login)'), h('input', { class: 'input', type: 'email', name: 'email', required: true, value: doctor?.email || '' })),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Phone'), h('input', { class: 'input', type: 'tel', name: 'phone', value: doctor?.phone || '' }))),
      isNew ? h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Login password'), h('input', { class: 'input', type: 'text', name: 'password', required: true, value: 'doctor123' }), h('span', { class: 'field-hint' }, 'The doctor can change it later')) : null,
      h('div', { class: 'form-grid three' },
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Room'), h('input', { class: 'input', name: 'room', value: doctor?.room || '' })),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Experience, years'), h('input', { class: 'input', type: 'number', min: 0, max: 70, name: 'experience_years', value: doctor?.experience_years ?? 5 })),
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Appointment length'),
          h('select', { class: 'input', name: 'slot_minutes', value: String(doctor?.slot_minutes || 30) }, [15, 20, 30, 40, 45, 60].map((m) => h('option', { value: String(m) }, `${m} min`))))),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'About the doctor'), h('textarea', { class: 'input', name: 'bio', rows: 3, value: doctor?.bio || '' })),
      doctor ? h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'is_active', checked: doctor.is_active }), 'Active (available for booking)') : null,
      h('div', { class: 'field' }, h('span', { class: 'field-label' }, 'Working hours'), hours.el));

    openModal({
      title: isNew ? 'New doctor' : `Editing: ${doctor.full_name}`,
      size: 'lg',
      body: form,
      actions: [
        { label: 'Cancel', variant: 'btn-ghost' },
        {
          label: 'Save',
          onClick: async () => {
            const data = readForm(form);
            if (!data.full_name || !data.email || (isNew && !data.password)) {
              toast('Fill in the full name, email and password', 'error');
              return false;
            }
            const payload = {
              full_name: data.full_name,
              email: data.email,
              phone: data.phone || '',
              specialization_id: Number(data.specialization_id),
              room: data.room || '',
              bio: data.bio || '',
              experience_years: data.experience_years ?? 0,
              slot_minutes: Number(data.slot_minutes),
            };
            const workingHours = hours.value();
            if (workingHours.some((w) => !w.start || !w.end || w.start >= w.end)) {
              toast('Check the schedule: start must be before end', 'error');
              return false;
            }
            try {
              if (isNew) {
                await api.post('/admin/doctors', { ...payload, password: data.password, working_hours: workingHours });
              } else {
                await api.put(`/admin/doctors/${doctor.id}`, { ...payload, is_active: data.is_active });
                await api.put(`/admin/doctors/${doctor.id}/working-hours`, workingHours);
              }
              toast(isNew ? 'Doctor added' : 'Changes saved');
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

  async function toggleActive(doctor) {
    if (doctor.is_active) {
      const ok = await confirmDialog({
        title: 'Deactivate doctor',
        message: `Deactivate ${doctor.full_name}? The doctor will disappear from the catalog and new appointments with them will not be possible.`,
        confirmText: 'Deactivate',
        danger: true,
      });
      if (!ok) return;
      try {
        await api.delete(`/admin/doctors/${doctor.id}`);
        toast('Doctor deactivated', 'info');
        reload();
      } catch (e) { toast(e.message, 'error'); }
    } else {
      try {
        const { id, full_name, email, phone, specialization_id, room, bio, experience_years, slot_minutes } = doctor;
        await api.put(`/admin/doctors/${id}`, {
          full_name, email, phone: phone || '', specialization_id, room: room || '', bio: bio || '', experience_years, slot_minutes, is_active: true,
        });
        toast('Doctor activated');
        reload();
      } catch (e) { toast(e.message, 'error'); }
    }
  }

  function render() {
    const rows = doctors.filter((d) => !query || `${d.full_name} ${d.specialization_name} ${d.email}`.toLowerCase().includes(query));
    setChildren(holder, table([
      { title: 'Doctor', render: (d) => h('div', { class: 'person' }, avatar(d.full_name, 'sm'), h('div', {}, h('b', {}, d.full_name), h('div', { class: 'muted small' }, d.email))) },
      { title: 'Specialization', render: (d) => h('div', {}, h('div', {}, d.specialization_name), h('div', { class: 'muted small nowrap' }, `${d.room ? `Room ${d.room} · ` : ''}${d.slot_minutes} min per visit`)) },
      { title: 'Experience', class: 'nowrap', render: (d) => experienceText(d.experience_years).replace(' of experience', '') },
      { title: 'Working days', render: (d) => workingDaysChips(d.working_hours) },
      { title: 'Status', render: (d) => activeBadge(d.is_active) },
      {
        title: '', class: 'col-actions', render: (d) => h('div', { class: 'actions end' },
          h('button', { type: 'button', class: 'icon-btn', title: 'Edit', onclick: () => openEditor(d) }, icon('edit', 17)),
          h('button', { type: 'button', class: `icon-btn ${d.is_active ? 'danger' : 'success'}`, title: d.is_active ? 'Deactivate' : 'Activate', onclick: () => toggleActive(d) }, icon('power', 17))),
      },
    ], rows, { empty: 'No doctors found', emptyIcon: 'stethoscope' }));
  }
  render();

  const search = h('input', { type: 'search', class: 'input', placeholder: 'Search by name, specialization or email', oninput: debounce(() => { query = search.value.trim().toLowerCase(); render(); }, 200) });

  return h('div', { class: 'stack-lg' },
    pageHeader('Doctors', `Total: ${doctors.length}, active: ${doctors.filter((d) => d.is_active).length}`,
      button('Add doctor', { onclick: () => openEditor() }, 'plus')),
    h('section', { class: 'card' },
      h('div', { class: 'filters' }, h('div', { class: 'search-box' }, icon('search', 18), search)),
      holder));
}
