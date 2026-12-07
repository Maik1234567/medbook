// Адмін: усі записи — фільтри, дії за станом запису, створення запису для пацієнта.
import { api } from '../api.js';
import {
  h, icon, pageHeader, table, statusBadge, toast, button, openModal, loader, errorBox, emptyState,
  fmtDate, fmtTime, STATUS_LABELS, toISODate, addDays, fmtDateLong, setChildren } from '../ui.js';
import { appointmentActions, slotPicker } from '../components.js';

export default async function adminAppointments() {
  const [doctors, patients] = await Promise.all([api.get('/admin/doctors'), api.get('/admin/patients')]);
  const filters = { status: '', doctor_id: '', from: toISODate(new Date()), to: toISODate(addDays(new Date(), 7)) };
  const holder = h('div', {});
  const counter = h('span', { class: 'muted' });

  const statusSel = h('select', { class: 'input', onchange: () => { filters.status = statusSel.value; load(); } },
    h('option', { value: '' }, 'Усі статуси'), Object.entries(STATUS_LABELS).map(([k, v]) => h('option', { value: k }, v)));
  const doctorSel = h('select', { class: 'input', onchange: () => { filters.doctor_id = doctorSel.value; load(); } },
    h('option', { value: '' }, 'Усі лікарі'), doctors.map((d) => h('option', { value: String(d.id) }, `${d.full_name} (${d.specialization_name})`)));
  const fromInput = h('input', { type: 'date', class: 'input', value: filters.from, onchange: () => { filters.from = fromInput.value; load(); } });
  const toInput = h('input', { type: 'date', class: 'input', value: filters.to, onchange: () => { filters.to = toInput.value; load(); } });

  async function load() {
    setChildren(holder, loader());
    try {
      const items = (await api.get('/admin/appointments', filters)).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
      counter.textContent = `Записів: ${items.length}`;
      setChildren(holder, table([
        { title: 'Дата і час', render: (a) => h('div', {}, h('b', {}, fmtDate(a.starts_at)), h('div', { class: 'muted small nowrap' }, `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}`)) },
        { title: 'Пацієнт', render: (a) => h('div', {}, h('div', {}, a.patient_name), h('div', { class: 'muted small' }, a.patient_phone || '')) },
        { title: 'Лікар', render: (a) => h('div', {}, h('div', {}, a.doctor_name), h('div', { class: 'muted small' }, `${a.specialization_name}${a.room ? ` · каб. ${a.room}` : ''}`)) },
        { title: 'Причина', render: (a) => h('span', { class: 'clamp-2' }, a.reason || '—') },
        { title: 'Статус', render: (a) => statusBadge(a.status) },
        { title: 'Дії', class: 'col-actions', render: (a) => appointmentActions(a, { onChange: load }) || h('span', { class: 'muted small' }, '—') },
      ], items, { empty: 'За обраними фільтрами записів немає', emptyIcon: 'calendar', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  function newAppointment() {
    const activeDoctors = doctors.filter((d) => d.is_active);
    const activePatients = patients.filter((p) => p.is_active);
    const patientSel = h('select', { class: 'input' }, h('option', { value: '' }, '— оберіть пацієнта —'), activePatients.map((p) => h('option', { value: String(p.id) }, `${p.full_name} · ${p.phone || p.email}`)));
    const docSel = h('select', { class: 'input' }, h('option', { value: '' }, '— оберіть лікаря —'), activeDoctors.map((d) => h('option', { value: String(d.id) }, `${d.full_name} (${d.specialization_name})`)));
    const reason = h('textarea', { class: 'input', rows: 2, placeholder: 'Причина звернення' });
    const pickerBox = h('div', { class: 'picker-box' }, emptyState('Оберіть лікаря, щоб побачити вільний час', 'stethoscope'));
    const chosen = h('div', { class: 'selected-info muted' }, 'Час не обрано');
    let picker = null;
    let slot = null;

    docSel.addEventListener('change', () => {
      slot = null;
      chosen.textContent = 'Час не обрано';
      const doctor = activeDoctors.find((d) => String(d.id) === docSel.value);
      if (!doctor) {
        setChildren(pickerBox, emptyState('Оберіть лікаря, щоб побачити вільний час', 'stethoscope'));
        return;
      }
      picker = slotPicker({
        doctor,
        onSelect: (s) => {
          slot = s;
          chosen.textContent = s ? `Обрано: ${fmtDateLong(s.start)}, ${fmtTime(s.start)}–${fmtTime(s.end)}` : 'Час не обрано';
          chosen.classList.toggle('muted', !s);
        },
      });
      setChildren(pickerBox, picker.el);
    });

    openModal({
      title: 'Новий запис на прийом',
      size: 'lg',
      body: h('div', { class: 'stack' },
        h('div', { class: 'form-grid' },
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Пацієнт'), patientSel),
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Лікар'), docSel)),
        pickerBox,
        chosen,
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Причина звернення'), reason)),
      actions: [
        { label: 'Скасувати', variant: 'btn-ghost' },
        {
          label: 'Створити запис',
          onClick: async () => {
            if (!patientSel.value || !docSel.value || !slot) {
              toast('Оберіть пацієнта, лікаря та час', 'error');
              return false;
            }
            try {
              await api.post('/appointments', {
                patient_id: Number(patientSel.value), doctor_id: Number(docSel.value), starts_at: slot.start, reason: reason.value.trim() || null,
              });
              toast('Запис створено, пацієнту надіслано підтвердження');
              load();
              return true;
            } catch (e) {
              toast(e.message, 'error');
              if (picker) picker.reload();
              return false;
            }
          },
        },
      ],
    });
  }

  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Записи на прийом', 'Керування розкладом клініки', button('Новий запис', { onclick: newAppointment }, 'plus')),
    h('section', { class: 'card' },
      h('div', { class: 'filters' },
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Статус'), statusSel),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Лікар'), doctorSel),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'З'), fromInput),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'По'), toInput),
        h('div', { class: 'filters-end' }, counter, h('button', { type: 'button', class: 'icon-btn', title: 'Оновити', onclick: load }, icon('refresh', 18)))),
      holder));
}
