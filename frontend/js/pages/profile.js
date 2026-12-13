import { api } from '../api.js';
import { auth } from '../store.js';
import { h, icon, avatar, toast, readForm, pageHeader, ROLE_LABELS, PREFERRED_CHANNEL_LABELS, fmtDate, toISODate } from '../ui.js';
import { workingHoursTable } from '../components.js';

export default async function profile() {
  const user = await api.get('/me/profile');
  const role = user.role;
  let workingHours = [];
  if (role === 'doctor') {
    try { workingHours = await api.get('/me/working-hours'); } catch { workingHours = user.working_hours || []; }
  }

  const submit = h('button', { type: 'submit', class: 'btn btn-primary' }, icon('check', 16), 'Save changes');
  const fields = [
    h('div', { class: 'form-grid' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Full name'), h('input', { class: 'input', name: 'full_name', value: user.full_name, required: true })),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Phone'), h('input', { class: 'input', type: 'tel', name: 'phone', value: user.phone || '' }))),
    h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Email (login)'), h('input', { class: 'input', value: user.email, disabled: true })),
  ];

  if (role === 'patient') {
    fields.push(h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Date of birth'),
      h('input', { class: 'input', type: 'date', name: 'birth_date', value: user.birth_date || '', max: toISODate(new Date()) })));
    fields.push(h('fieldset', { class: 'field' },
      h('legend', { class: 'field-label' }, 'How to send reminders'),
      h('div', { class: 'radio-cards' }, Object.entries(PREFERRED_CHANNEL_LABELS).map(([value, label]) => h('label', { class: 'radio-card' },
        h('input', { type: 'radio', name: 'preferred_channel', value, checked: user.preferred_channel === value }),
        h('span', {}, icon(value === 'sms' ? 'sms' : value === 'email' ? 'mail' : 'bell', 18), label)))),
      h('span', { class: 'field-hint' }, 'In-app notifications are always delivered.')));
  }
  if (role === 'doctor') {
    fields.push(h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'About me (visible to patients)'),
      h('textarea', { class: 'input', name: 'bio', rows: 5, value: user.bio || '' })));
  }

  const form = h('form', { class: 'stack' }, fields, h('div', { class: 'form-actions' }, submit));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = readForm(form);
    const payload = { full_name: data.full_name, phone: data.phone || '' };
    if (role === 'patient') Object.assign(payload, { birth_date: data.birth_date, preferred_channel: data.preferred_channel });
    if (role === 'doctor') payload.bio = data.bio || '';
    submit.disabled = true;
    try {
      const updated = await api.patch('/me/profile', payload);
      auth.updateUser(updated);
      toast('Profile updated');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      submit.disabled = false;
    }
  });

  const side = h('aside', { class: 'card profile-side' },
    avatar(user.full_name, 'xl'),
    h('h2', {}, user.full_name),
    h('span', { class: `role-pill role-${role}` }, ROLE_LABELS[role]),
    h('ul', { class: 'info-list' },
      h('li', {}, icon('mail', 16), user.email),
      user.phone ? h('li', {}, icon('phone', 16), user.phone) : null,
      role === 'patient' && user.birth_date ? h('li', {}, icon('calendar', 16), `Date of birth: ${fmtDate(user.birth_date)}`) : null,
      role === 'doctor' ? h('li', {}, icon('stethoscope', 16), user.specialization_name) : null,
      role === 'doctor' && user.room ? h('li', {}, icon('door', 16), `Room ${user.room}`) : null,
      role === 'doctor' ? h('li', {}, icon('clock', 16), `Appointment: ${user.slot_minutes} min`) : null,
      user.created_at ? h('li', {}, icon('user', 16), `Member since ${fmtDate(user.created_at)}`) : null));

  return h('div', { class: 'container page' },
    pageHeader('My profile', 'Contact details and settings'),
    h('div', { class: 'profile-layout' },
      side,
      h('div', { class: 'stack-lg' },
        h('section', { class: 'card' }, h('h2', { class: 'card-title' }, 'Personal details'), form),
        role === 'doctor' ? h('section', { class: 'card' },
          h('h2', { class: 'card-title' }, 'My working hours'),
          h('p', { class: 'muted small' }, 'Working hours are set by the clinic administrator.'),
          workingHoursTable(workingHours)) : null)));
}
