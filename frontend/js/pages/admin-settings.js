// Адмін: налаштування клініки та правил запису/нагадувань.
import { api } from '../api.js';
import { h, icon, pageHeader, toast, readForm } from '../ui.js';

const NUMBER_FIELDS = [
  ['reminder_hours_before', 'Нагадування за, год', 'За скільки годин до прийому надсилати нагадування', 1, 168],
  ['booking_horizon_days', 'Горизонт запису, днів', 'На скільки днів наперед пацієнт може записатися', 1, 180],
  ['max_active_appointments', 'Макс. активних записів', 'Скільки майбутніх записів може мати один пацієнт', 1, 20],
  ['cancel_min_hours', 'Скасування не пізніше ніж за, год', 'Мінімальний час до прийому для скасування пацієнтом', 0, 72],
];

export default async function adminSettings() {
  const settings = await api.get('/admin/settings');
  const submit = h('button', { type: 'submit', class: 'btn btn-primary' }, icon('check', 16), 'Зберегти налаштування');

  const form = h('form', { class: 'stack-lg' },
    h('section', { class: 'card' },
      h('h2', { class: 'card-title' }, icon('home', 18), 'Інформація про клініку'),
      h('div', { class: 'stack' },
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Назва клініки'), h('input', { class: 'input', name: 'clinic_name', value: settings.clinic_name || '' })),
        h('div', { class: 'form-grid' },
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Телефон'), h('input', { class: 'input', name: 'clinic_phone', value: settings.clinic_phone || '' })),
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Адреса'), h('input', { class: 'input', name: 'clinic_address', value: settings.clinic_address || '' }))))),
    h('section', { class: 'card' },
      h('h2', { class: 'card-title' }, icon('settings', 18), 'Правила запису та нагадувань'),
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
      toast('Налаштування збережено');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      submit.disabled = false;
    }
  });

  return h('div', { class: 'stack-lg' },
    pageHeader('Налаштування', 'Параметри, які використовують правила валідації запису та планувальник нагадувань'),
    form);
}
