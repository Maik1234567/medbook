import { api } from '../api.js';
import { auth } from '../store.js';
import { h, icon, avatar, openModal, toast, fmtDateLong, fmtTime, relativeDay, plural, setChildren } from '../ui.js';
import { slotPicker, workingHoursTable, experienceText } from '../components.js';

export default async function doctorDetail({ params, navigate }) {
  const [doctor, clinic] = await Promise.all([api.get(`/doctors/${params.id}`), api.get('/clinic').catch(() => ({}))]);
  const days = Math.max(1, Math.min(Number(clinic.booking_horizon_days) || 14, 14));

  const profile = h('aside', { class: 'card doctor-profile' },
    h('div', { class: 'dp-head' },
      avatar(doctor.full_name, 'xl'),
      h('h1', {}, doctor.full_name),
      h('span', { class: 'spec-tag lg' }, icon('stethoscope', 15), doctor.specialization_name)),
    h('ul', { class: 'info-list' },
      h('li', {}, icon('briefcase', 17), experienceText(doctor.experience_years)),
      doctor.room ? h('li', {}, icon('door', 17), `Room ${doctor.room}`) : null,
      h('li', {}, icon('clock', 17), `Appointment length: ${doctor.slot_minutes} min`),
      doctor.phone ? h('li', {}, icon('phone', 17), doctor.phone) : null),
    doctor.bio ? h('div', { class: 'dp-section' }, h('h3', {}, 'About the doctor'), h('p', {}, doctor.bio)) : null,
    h('div', { class: 'dp-section' }, h('h3', {}, 'Working hours'), workingHoursTable(doctor.working_hours)));

  const reason = h('textarea', { class: 'input', rows: 3, maxlength: 500, placeholder: 'Briefly describe your symptoms or the purpose of the visit (e.g. preventive check-up, chest pain during exercise)' });
  const submit = h('button', { type: 'button', class: 'btn btn-primary btn-lg btn-block', disabled: true }, icon('check', 18), 'Book appointment');
  const selectedInfo = h('div', { class: 'selected-info muted' }, 'Select a date and a free time');

  const picker = slotPicker({
    doctor,
    days,
    onSelect: (slot) => {
      submit.disabled = !slot;
      setChildren(selectedInfo, slot
        ? h('span', {}, icon('calendar', 16), h('b', {}, `${relativeDay(slot.start)}, ${fmtDateLong(slot.start)}`), ` at ${fmtTime(slot.start)}–${fmtTime(slot.end)}`)
        : 'Select a date and a free time');
      selectedInfo.classList.toggle('muted', !slot);
    },
  });

  let bookingFooter;
  if (auth.role === 'patient') {
    submit.addEventListener('click', () => confirmBooking());
    bookingFooter = h('div', { class: 'booking-footer' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Reason for visit'), reason),
      selectedInfo,
      submit);
  } else if (!auth.isAuthenticated) {
    bookingFooter = h('div', { class: 'notice' },
      icon('info', 20),
      h('div', {},
        h('b', {}, 'To book, sign in to your patient account'),
        h('p', { class: 'muted' }, 'Signing up takes less than a minute. After signing in you will return to this page.'),
        h('div', { class: 'actions' },
          h('button', { type: 'button', class: 'btn btn-primary', onclick: () => { auth.setRedirect(`/doctors/${doctor.id}`); navigate('/login'); } }, 'Sign in'),
          h('button', { type: 'button', class: 'btn btn-outline', onclick: () => { auth.setRedirect(`/doctors/${doctor.id}`); navigate('/register'); } }, 'Sign up'))));
  } else {
    bookingFooter = h('div', { class: 'notice' }, icon('info', 20),
      h('div', {}, h('b', {}, 'Online booking is available to patients'),
        auth.role === 'admin'
          ? h('p', { class: 'muted' }, 'An administrator can create an appointment for a patient in the "Appointments" section.')
          : h('p', { class: 'muted' }, 'You are viewing the schedule as a doctor.')));
  }

  function confirmBooking() {
    const slot = picker.selected;
    if (!slot) return;
    const summary = h('div', { class: 'booking-summary' },
      h('div', { class: 'bs-doctor' }, avatar(doctor.full_name, 'md'), h('div', {}, h('b', {}, doctor.full_name), h('span', { class: 'muted' }, doctor.specialization_name))),
      h('dl', {},
        h('dt', {}, 'Date'), h('dd', {}, `${relativeDay(slot.start)}, ${fmtDateLong(slot.start)}`),
        h('dt', {}, 'Time'), h('dd', {}, `${fmtTime(slot.start)} – ${fmtTime(slot.end)}`),
        doctor.room ? [h('dt', {}, 'Room'), h('dd', {}, doctor.room)] : null,
        h('dt', {}, 'Reason'), h('dd', {}, reason.value.trim() || '—')),
      h('p', { class: 'muted small' }, 'After booking you will receive a confirmation, and a reminder the day before.'));
    openModal({
      title: 'Confirm booking',
      body: summary,
      actions: [
        { label: 'Back', variant: 'btn-ghost' },
        {
          label: 'Confirm booking',
          variant: 'btn-primary',
          onClick: async () => {
            try {
              await api.post('/appointments', { doctor_id: doctor.id, starts_at: slot.start, reason: reason.value.trim() || null });
              toast('You have successfully booked an appointment!');
              navigate('/my/appointments');
              return true;
            } catch (e) {
              toast(e.message, 'error');
              picker.reload();
              return true;
            }
          },
        },
      ],
    });
  }

  return h('div', { class: 'container page' },
    h('a', { href: '#/doctors', class: 'back-link' }, icon('chevronLeft', 16), 'Back to doctors'),
    h('div', { class: 'doctor-layout' },
      profile,
      h('section', { class: 'card booking-card' },
        h('div', { class: 'booking-head' },
          h('h2', {}, 'Book an appointment'),
          h('p', { class: 'muted' }, `Showing the next ${days} ${plural(days, ['day', 'days'])}. Days when the doctor is not seeing patients are greyed out.`)),
        h('div', { class: 'step-title' }, h('span', { class: 'num' }, '1'), 'Select a date and time'),
        picker.el,
        h('div', { class: 'step-title' }, h('span', { class: 'num' }, '2'), 'Confirm the booking'),
        bookingFooter)));
}
