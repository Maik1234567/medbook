// Сторінка лікаря: профіль, графік роботи, вибір дати/часу і запис на прийом.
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
      doctor.room ? h('li', {}, icon('door', 17), `Кабінет ${doctor.room}`) : null,
      h('li', {}, icon('clock', 17), `Тривалість прийому — ${doctor.slot_minutes} хв`),
      doctor.phone ? h('li', {}, icon('phone', 17), doctor.phone) : null),
    doctor.bio ? h('div', { class: 'dp-section' }, h('h3', {}, 'Про лікаря'), h('p', {}, doctor.bio)) : null,
    h('div', { class: 'dp-section' }, h('h3', {}, 'Графік роботи'), workingHoursTable(doctor.working_hours)));

  const reason = h('textarea', { class: 'input', rows: 3, maxlength: 500, placeholder: 'Коротко опишіть скарги або мету візиту (наприклад: профілактичний огляд, біль у грудях під час навантаження)' });
  const submit = h('button', { type: 'button', class: 'btn btn-primary btn-lg btn-block', disabled: true }, icon('check', 18), 'Записатися на прийом');
  const selectedInfo = h('div', { class: 'selected-info muted' }, 'Оберіть дату та вільний час');

  const picker = slotPicker({
    doctor,
    days,
    onSelect: (slot) => {
      submit.disabled = !slot;
      setChildren(selectedInfo, slot
        ? h('span', {}, icon('calendar', 16), h('b', {}, `${relativeDay(slot.start)}, ${fmtDateLong(slot.start)}`), ` о ${fmtTime(slot.start)}–${fmtTime(slot.end)}`)
        : 'Оберіть дату та вільний час');
      selectedInfo.classList.toggle('muted', !slot);
    },
  });

  let bookingFooter;
  if (auth.role === 'patient') {
    submit.addEventListener('click', () => confirmBooking());
    bookingFooter = h('div', { class: 'booking-footer' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Причина звернення'), reason),
      selectedInfo,
      submit);
  } else if (!auth.isAuthenticated) {
    bookingFooter = h('div', { class: 'notice' },
      icon('info', 20),
      h('div', {},
        h('b', {}, 'Щоб записатися, увійдіть у кабінет пацієнта'),
        h('p', { class: 'muted' }, 'Реєстрація займає менше хвилини. Після входу ви повернетеся на цю сторінку.'),
        h('div', { class: 'actions' },
          h('button', { type: 'button', class: 'btn btn-primary', onclick: () => { auth.setRedirect(`/doctors/${doctor.id}`); navigate('/login'); } }, 'Увійти'),
          h('button', { type: 'button', class: 'btn btn-outline', onclick: () => { auth.setRedirect(`/doctors/${doctor.id}`); navigate('/register'); } }, 'Зареєструватися'))));
  } else {
    bookingFooter = h('div', { class: 'notice' }, icon('info', 20),
      h('div', {}, h('b', {}, 'Онлайн-запис доступний для пацієнтів'),
        auth.role === 'admin'
          ? h('p', { class: 'muted' }, 'Адміністратор може створити запис для пацієнта в розділі «Записи на прийом».')
          : h('p', { class: 'muted' }, 'Ви переглядаєте розклад як лікар.')));
  }

  function confirmBooking() {
    const slot = picker.selected;
    if (!slot) return;
    const summary = h('div', { class: 'booking-summary' },
      h('div', { class: 'bs-doctor' }, avatar(doctor.full_name, 'md'), h('div', {}, h('b', {}, doctor.full_name), h('span', { class: 'muted' }, doctor.specialization_name))),
      h('dl', {},
        h('dt', {}, 'Дата'), h('dd', {}, `${relativeDay(slot.start)}, ${fmtDateLong(slot.start)}`),
        h('dt', {}, 'Час'), h('dd', {}, `${fmtTime(slot.start)} – ${fmtTime(slot.end)}`),
        doctor.room ? [h('dt', {}, 'Кабінет'), h('dd', {}, doctor.room)] : null,
        h('dt', {}, 'Причина'), h('dd', {}, reason.value.trim() || '—')),
      h('p', { class: 'muted small' }, 'Після запису ви отримаєте підтвердження, а напередодні — нагадування.'));
    openModal({
      title: 'Підтвердження запису',
      body: summary,
      actions: [
        { label: 'Назад', variant: 'btn-ghost' },
        {
          label: 'Підтвердити запис',
          variant: 'btn-primary',
          onClick: async () => {
            try {
              await api.post('/appointments', { doctor_id: doctor.id, starts_at: slot.start, reason: reason.value.trim() || null });
              toast('Ви успішно записані на прийом!');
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
    h('a', { href: '#/doctors', class: 'back-link' }, icon('chevronLeft', 16), 'До списку лікарів'),
    h('div', { class: 'doctor-layout' },
      profile,
      h('section', { class: 'card booking-card' },
        h('div', { class: 'booking-head' },
          h('h2', {}, 'Запис на прийом'),
          h('p', { class: 'muted' }, `Показано найближчі ${days} ${plural(days, ['день', 'дні', 'днів'])}. Сірим позначено дні, коли лікар не приймає.`)),
        h('div', { class: 'step-title' }, h('span', { class: 'num' }, '1'), 'Оберіть дату і час'),
        picker.el,
        h('div', { class: 'step-title' }, h('span', { class: 'num' }, '2'), 'Підтвердіть запис'),
        bookingFooter)));
}
