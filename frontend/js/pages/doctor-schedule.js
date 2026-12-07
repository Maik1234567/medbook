// Кабінет лікаря: розклад на день і тиждень, дії із записами (підтвердити/завершити/неявка/скасувати).
import { api } from '../api.js';
import { auth } from '../store.js';
import {
  h, icon, loader, emptyState, errorBox, statusBadge, toISODate, parseLocal, addDays, apiWeekday,
  WEEKDAYS_SHORT, fmtTime, fmtDateLong, relativeDay, statTile, plural, setChildren } from '../ui.js';
import { appointmentActions } from '../components.js';

function mondayOf(date) {
  return addDays(date, -apiWeekday(date));
}

export default async function doctorSchedule({ query }) {
  let current = query.date || toISODate(new Date());
  const weekStrip = h('div', { class: 'week-strip' });
  const dayTitle = h('h2', { class: 'day-title' });
  const statsRow = h('div', { class: 'stats-row compact' });
  const timeline = h('div', { class: 'timeline' });
  const dateInput = h('input', { type: 'date', class: 'input input-date', value: current, onchange: () => setDate(dateInput.value) });

  function setDate(iso) {
    if (!iso) return;
    current = iso;
    dateInput.value = iso;
    history.replaceState(null, '', `#/doctor/schedule?date=${iso}`);
    refresh();
  }

  async function loadWeek() {
    const monday = mondayOf(parseLocal(current));
    const days = Array.from({ length: 7 }, (_, i) => addDays(monday, i));
    try {
      const items = await api.get('/me/appointments', { scope: 'all', from: toISODate(days[0]), to: toISODate(days[6]) });
      const counts = new Map();
      for (const a of items) {
        if (a.status === 'cancelled') continue;
        const key = a.starts_at.slice(0, 10);
        counts.set(key, (counts.get(key) || 0) + 1);
      }
      const today = toISODate(new Date());
      setChildren(weekStrip, ...days.map((d, i) => {
        const iso = toISODate(d);
        const n = counts.get(iso) || 0;
        return h('button', { type: 'button', class: `week-day ${iso === current ? 'active' : ''} ${iso === today ? 'today' : ''}`, onclick: () => setDate(iso) },
          h('span', { class: 'wd' }, WEEKDAYS_SHORT[i]),
          h('span', { class: 'dd' }, d.getDate()),
          h('span', { class: `cnt ${n ? '' : 'zero'}` }, n ? `${n} ${plural(n, ['прийом', 'прийоми', 'прийомів'])}` : 'вільно'));
      }));
    } catch {
      setChildren(weekStrip);
    }
  }

  async function loadDay() {
    setChildren(timeline, loader());
    setChildren(dayTitle, icon('calendar', 20), `${relativeDay(current)}, ${fmtDateLong(current)}`);
    try {
      const items = (await api.get('/me/appointments', { scope: 'all', date: current }))
        .sort((a, b) => a.starts_at.localeCompare(b.starts_at));
      const count = (pred) => items.filter(pred).length;
      setChildren(statsRow, 
        statTile('Записів на день', count((a) => a.status !== 'cancelled'), 'calendar', 'teal'),
        statTile('Очікують підтвердження', count((a) => a.status === 'scheduled'), 'clock', 'blue'),
        statTile('Підтверджено', count((a) => a.status === 'confirmed'), 'check', 'green'),
        statTile('Завершено', count((a) => a.status === 'completed'), 'file', 'slate'));
      if (!items.length) {
        setChildren(timeline, emptyState('На цей день записів немає', 'calendar'));
        return;
      }
      setChildren(timeline, ...items.map((a) => h('div', { class: `tl-row status-${a.status}` },
        h('div', { class: 'tl-time' }, h('b', {}, fmtTime(a.starts_at)), h('span', {}, fmtTime(a.ends_at))),
        h('div', { class: 'tl-card card' },
          h('div', { class: 'tl-head' },
            h('div', {},
              h('h3', {}, a.patient_name),
              h('div', { class: 'meta-row' },
                a.patient_phone ? h('span', {}, icon('phone', 14), a.patient_phone) : null,
                a.room ? h('span', {}, icon('door', 14), `Каб. ${a.room}`) : null)),
            statusBadge(a.status)),
          a.reason ? h('p', { class: 'appt-reason' }, h('b', {}, 'Скарги: '), a.reason) : null,
          a.doctor_notes ? h('div', { class: 'doctor-notes' }, h('div', { class: 'dn-title' }, icon('file', 14), 'Висновок'), h('p', {}, a.doctor_notes)) : null,
          appointmentActions(a, { onChange: refresh })))));
    } catch (e) {
      setChildren(timeline, errorBox(e));
    }
  }

  function refresh() {
    loadWeek();
    loadDay();
  }

  refresh();

  return h('div', { class: 'container page' },
    h('div', { class: 'page-header' },
      h('div', {}, h('h1', {}, 'Мій розклад'), h('p', { class: 'muted' }, `${auth.user.full_name} · ${auth.user.specialization_name || 'лікар'}`)),
      h('div', { class: 'date-nav' },
        h('button', { type: 'button', class: 'icon-btn bordered', title: 'Попередній день', onclick: () => setDate(toISODate(addDays(parseLocal(current), -1))) }, icon('chevronLeft', 18)),
        dateInput,
        h('button', { type: 'button', class: 'icon-btn bordered', title: 'Наступний день', onclick: () => setDate(toISODate(addDays(parseLocal(current), 1))) }, icon('chevronRight', 18)),
        h('button', { type: 'button', class: 'btn btn-outline', onclick: () => setDate(toISODate(new Date())) }, 'Сьогодні'))),
    weekStrip,
    statsRow,
    dayTitle,
    timeline);
}
