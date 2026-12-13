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
    h('option', { value: '' }, 'All statuses'), Object.entries(STATUS_LABELS).map(([k, v]) => h('option', { value: k }, v)));
  const doctorSel = h('select', { class: 'input', onchange: () => { filters.doctor_id = doctorSel.value; load(); } },
    h('option', { value: '' }, 'All doctors'), doctors.map((d) => h('option', { value: String(d.id) }, `${d.full_name} (${d.specialization_name})`)));
  const fromInput = h('input', { type: 'date', class: 'input', value: filters.from, onchange: () => { filters.from = fromInput.value; load(); } });
  const toInput = h('input', { type: 'date', class: 'input', value: filters.to, onchange: () => { filters.to = toInput.value; load(); } });

  async function load() {
    setChildren(holder, loader());
    try {
      const items = (await api.get('/admin/appointments', filters)).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
      counter.textContent = `Appointments: ${items.length}`;
      setChildren(holder, table([
        { title: 'Date and time', render: (a) => h('div', {}, h('b', {}, fmtDate(a.starts_at)), h('div', { class: 'muted small nowrap' }, `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}`)) },
        { title: 'Patient', render: (a) => h('div', {}, h('div', {}, a.patient_name), h('div', { class: 'muted small' }, a.patient_phone || '')) },
        { title: 'Doctor', render: (a) => h('div', {}, h('div', {}, a.doctor_name), h('div', { class: 'muted small' }, `${a.specialization_name}${a.room ? ` · room ${a.room}` : ''}`)) },
        { title: 'Reason', render: (a) => h('span', { class: 'clamp-2' }, a.reason || '—') },
        { title: 'Status', render: (a) => statusBadge(a.status) },
        { title: 'Actions', class: 'col-actions', render: (a) => appointmentActions(a, { onChange: load }) || h('span', { class: 'muted small' }, '—') },
      ], items, { empty: 'No appointments match the selected filters', emptyIcon: 'calendar', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  function newAppointment() {
    const activeDoctors = doctors.filter((d) => d.is_active);
    const activePatients = patients.filter((p) => p.is_active);
    const patientSel = h('select', { class: 'input' }, h('option', { value: '' }, '— select a patient —'), activePatients.map((p) => h('option', { value: String(p.id) }, `${p.full_name} · ${p.phone || p.email}`)));
    const docSel = h('select', { class: 'input' }, h('option', { value: '' }, '— select a doctor —'), activeDoctors.map((d) => h('option', { value: String(d.id) }, `${d.full_name} (${d.specialization_name})`)));
    const reason = h('textarea', { class: 'input', rows: 2, placeholder: 'Reason for visit' });
    const pickerBox = h('div', { class: 'picker-box' }, emptyState('Select a doctor to see free times', 'stethoscope'));
    const chosen = h('div', { class: 'selected-info muted' }, 'No time selected');
    let picker = null;
    let slot = null;

    docSel.addEventListener('change', () => {
      slot = null;
      chosen.textContent = 'No time selected';
      const doctor = activeDoctors.find((d) => String(d.id) === docSel.value);
      if (!doctor) {
        setChildren(pickerBox, emptyState('Select a doctor to see free times', 'stethoscope'));
        return;
      }
      picker = slotPicker({
        doctor,
        onSelect: (s) => {
          slot = s;
          chosen.textContent = s ? `Selected: ${fmtDateLong(s.start)}, ${fmtTime(s.start)}–${fmtTime(s.end)}` : 'No time selected';
          chosen.classList.toggle('muted', !s);
        },
      });
      setChildren(pickerBox, picker.el);
    });

    openModal({
      title: 'New appointment',
      size: 'lg',
      body: h('div', { class: 'stack' },
        h('div', { class: 'form-grid' },
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Patient'), patientSel),
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Doctor'), docSel)),
        pickerBox,
        chosen,
        h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Reason for visit'), reason)),
      actions: [
        { label: 'Cancel', variant: 'btn-ghost' },
        {
          label: 'Create appointment',
          onClick: async () => {
            if (!patientSel.value || !docSel.value || !slot) {
              toast('Select a patient, a doctor and a time', 'error');
              return false;
            }
            try {
              await api.post('/appointments', {
                patient_id: Number(patientSel.value), doctor_id: Number(docSel.value), starts_at: slot.start, reason: reason.value.trim() || null,
              });
              toast('Appointment created, confirmation sent to the patient');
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
    pageHeader('Appointments', 'Manage the clinic schedule', button('New appointment', { onclick: newAppointment }, 'plus')),
    h('section', { class: 'card' },
      h('div', { class: 'filters' },
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Status'), statusSel),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Doctor'), doctorSel),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'From'), fromInput),
        h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'To'), toInput),
        h('div', { class: 'filters-end' }, counter, h('button', { type: 'button', class: 'icon-btn', title: 'Refresh', onclick: load }, icon('refresh', 18)))),
      holder));
}
