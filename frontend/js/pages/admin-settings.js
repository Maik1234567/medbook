import { api } from '../api.js';
import { h, icon, pageHeader, toast, readForm } from '../ui.js';

const NUMBER_FIELDS = [
  ['reminder_hours_before', 'Reminder lead time, h', 'How many hours before the appointment to send a reminder', 1, 168],
  ['booking_horizon_days', 'Booking horizon, days', 'How many days ahead a patient can book', 1, 180],
  ['max_active_appointments', 'Max active appointments', 'How many upcoming appointments one patient can have', 1, 20],
  ['cancel_min_hours', 'Cancel no later than, h', 'Minimum time before the appointment for a patient to cancel', 0, 72],
];

export default async function adminSettings() {
  const settings = await api.get('/admin/settings');
  const submit = h('button', { type: 'submit', class: 'btn btn-primary' }, icon('check', 16), 'Save settings');

  const form = h('form', { class: 'stack-lg' },
    h('section', { class: 'card' },
      h('h2', { class: 'card-title' }, icon('home', 18), 'Clinic information'),
      h('div', { class: 'stack' },
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Clinic name'), h('input', { class: 'input', name: 'clinic_name', value: settings.clinic_name || '' })),
        h('div', { class: 'form-grid' },
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Phone'), h('input', { class: 'input', name: 'clinic_phone', value: settings.clinic_phone || '' })),
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Address'), h('input', { class: 'input', name: 'clinic_address', value: settings.clinic_address || '' }))))),
    h('section', { class: 'card' },
      h('h2', { class: 'card-title' }, icon('settings', 18), 'Booking and reminder rules'),
      h('div', { class: 'form-grid' }, NUMBER_FIELDS.map(([name, label, hint, min, max]) => h('label', { class: 'field' },
        h('span', { class: 'field-label' }, label),
        h('input', { class: 'input', type: 'number', name, min, max, value: settings[name] ?? '' }),
        h('span', { class: 'field-hint' }, hint))))),
    h('div', { class: 'form-actions' }, submit));

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = readForm(form);
    submit.disabled = true;
    try {
      await api.put('/admin/settings', data);
      toast('Settings saved');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      submit.disabled = false;
    }
  });

  return h('div', { class: 'stack-lg' },
    pageHeader('Settings', 'Parameters used by the booking validation rules and the reminder scheduler'),
    form);
}
