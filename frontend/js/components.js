// Повторно використовувані компоненти: картка лікаря, вибір слоту, дії із записом, картка запису.
import { api } from './api.js';
import {
  h, icon, avatar, toast, confirmDialog, promptDialog, statusBadge, loader, emptyState,
  WEEKDAYS, WEEKDAYS_SHORT, addDays, toISODate, apiWeekday, fmtTime, fmtDateTime, parseLocal,
  fmtMonthShortStr, plural, relativeDay, setChildren } from './ui.js';

/* ----------------------------- Лікар ----------------------------- */

export function experienceText(years) {
  if (years === null || years === undefined) return 'Стаж не вказано';
  return `Стаж ${years} ${plural(years, ['рік', 'роки', 'років'])}`;
}

export function workingDaysChips(workingHours = []) {
  const days = new Set(workingHours.map((w) => w.weekday));
  return h('div', { class: 'weekday-chips' }, WEEKDAYS_SHORT.map((d, i) => h('span', { class: `weekday-chip ${days.has(i) ? 'on' : ''}`, title: WEEKDAYS[i] }, d)));
}

export function doctorCard(doctor, navigate) {
  const go = () => navigate(`/doctors/${doctor.id}`);
  return h('article', { class: 'doctor-card card card-hover', tabindex: '0', onclick: go, onkeydown: (e) => { if (e.key === 'Enter') go(); } },
    h('div', { class: 'doctor-card-head' },
      avatar(doctor.full_name, 'lg'),
      h('div', {},
        h('h3', {}, doctor.full_name),
        h('span', { class: 'spec-tag' }, icon('stethoscope', 14), doctor.specialization_name))),
    h('div', { class: 'meta-row' },
      h('span', {}, icon('briefcase', 15), experienceText(doctor.experience_years)),
      doctor.room ? h('span', {}, icon('door', 15), `Каб. ${doctor.room}`) : null,
      h('span', {}, icon('clock', 15), `${doctor.slot_minutes} хв`)),
    doctor.bio ? h('p', { class: 'doctor-bio clamp-3' }, doctor.bio) : null,
    h('div', { class: 'doctor-card-foot' },
      workingDaysChips(doctor.working_hours),
      h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: (e) => { e.stopPropagation(); go(); } }, 'Записатися', icon('arrowRight', 15))));
}

export function workingHoursTable(workingHours = []) {
  const byDay = new Map(workingHours.map((w) => [w.weekday, w]));
  return h('table', { class: 'hours-table' },
    h('tbody', {}, WEEKDAYS.map((day, i) => {
      const w = byDay.get(i);
      return h('tr', { class: w ? '' : 'off' }, h('td', {}, day), h('td', {}, w ? `${w.start} – ${w.end}` : 'Вихідний'));
    })));
}

/* ----------------------------- Вибір дати й часу ----------------------------- */

/**
 * Компонент вибору слоту: стрічка дат на N днів + сітка вільного часу.
 * onSelect(slot | null) викликається при виборі/скиданні слоту.
 */
export function slotPicker({ doctor, days = 14, onSelect = () => {} }) {
  const workDays = new Set((doctor.working_hours || []).map((w) => w.weekday));
  const today = new Date();
  const dates = Array.from({ length: days }, (_, i) => addDays(today, i));
  let selectedDate = null;
  let selectedSlot = null;
  const dateStrip = h('div', { class: 'date-strip' });
  const slotsBox = h('div', { class: 'slots-box' });

  function renderDates() {
    setChildren(dateStrip, ...dates.map((d) => {
      const iso = toISODate(d);
      const works = workDays.has(apiWeekday(d));
      return h('button', {
        type: 'button',
        class: `date-pill ${iso === selectedDate ? 'active' : ''}`,
        disabled: !works,
        title: works ? '' : 'Лікар не працює в цей день',
        onclick: () => selectDate(iso),
      },
      h('span', { class: 'dp-wd' }, WEEKDAYS_SHORT[apiWeekday(d)]),
      h('span', { class: 'dp-day' }, d.getDate()),
      h('span', { class: 'dp-mon' }, fmtMonthShortStr(d)));
    }));
  }

  /** autoAdvance: при першому відкритті перескакуємо на найближчий день, де є вільні слоти. */
  async function selectDate(iso, autoAdvance = false) {
    selectedDate = iso;
    selectedSlot = null;
    onSelect(null);
    renderDates();
    setChildren(slotsBox, loader('Шукаємо вільний час…'));
    try {
      const data = await api.get(`/doctors/${doctor.id}/slots`, { date: iso });
      const slots = data.slots || [];
      if (autoAdvance && !slots.some((s) => s.available)) {
        const next = dates.find((d) => toISODate(d) > iso && workDays.has(apiWeekday(d)));
        if (next) return selectDate(toISODate(next), true);
      }
      if (selectedDate === iso) renderSlots(slots);
    } catch (e) {
      setChildren(slotsBox, emptyState(e.message, 'alert'));
    }
    return undefined;
  }

  function renderSlots(slots) {
    if (!slots.length) {
      setChildren(slotsBox, emptyState('У цей день лікар не приймає', 'calendar'));
      return;
    }
    const free = slots.filter((s) => s.available).length;
    const grid = h('div', { class: 'slot-grid' }, slots.map((slot) => {
      const btn = h('button', {
        type: 'button',
        class: `slot ${slot.available ? '' : 'taken'}`,
        disabled: !slot.available,
        title: slot.available ? `${fmtTime(slot.start)} – ${fmtTime(slot.end)}` : 'Зайнято',
        onclick: () => {
          selectedSlot = slot;
          grid.querySelectorAll('.slot').forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          onSelect(slot);
        },
      }, fmtTime(slot.start));
      return btn;
    }));
    setChildren(slotsBox, 
      h('div', { class: 'slots-caption' },
        h('span', {}, `${relativeDay(selectedDate)}, ${parseLocal(selectedDate).getDate()} ${fmtMonthShortStr(selectedDate)}`),
        h('span', { class: free ? 'ok' : 'warn' }, free ? `${free} ${plural(free, ['вільний слот', 'вільні слоти', 'вільних слотів'])}` : 'Вільних слотів немає')),
      grid,
      h('div', { class: 'slot-legend' }, h('span', {}, h('i', { class: 'lg-free' }), 'вільно'), h('span', {}, h('i', { class: 'lg-taken' }), 'зайнято'), h('span', {}, h('i', { class: 'lg-active' }), 'обрано')));
  }

  renderDates();
  const firstWorking = dates.find((d) => workDays.has(apiWeekday(d)));
  if (firstWorking) selectDate(toISODate(firstWorking), true);
  else setChildren(slotsBox, emptyState('Графік роботи лікаря ще не заповнено', 'calendar'));

  return {
    el: h('div', { class: 'slot-picker' }, dateStrip, slotsBox),
    get selected() { return selectedSlot; },
    reload: () => selectedDate && selectDate(selectedDate),
  };
}

/* ----------------------------- Дії із записом (State pattern у UI) ----------------------------- */

const ACTION_META = {
  confirm: { label: 'Підтвердити', variant: 'btn-primary', icon: 'check' },
  complete: { label: 'Завершити', variant: 'btn-success', icon: 'check' },
  no_show: { label: "Не з'явився", variant: 'btn-warning', icon: 'x' },
  cancel: { label: 'Скасувати', variant: 'btn-outline-danger', icon: 'x' },
};

async function runAction(appt, action, onChange) {
  const when = fmtDateTime(appt.starts_at);
  try {
    let updated;
    if (action === 'confirm') {
      updated = await api.post(`/appointments/${appt.id}/confirm`);
      toast('Запис підтверджено');
    } else if (action === 'complete') {
      const notes = await promptDialog({
        title: 'Завершення прийому',
        message: `${appt.patient_name} · ${when}`,
        label: 'Висновок і рекомендації лікаря',
        placeholder: 'Наприклад: призначено аналізи, повторний огляд через 2 тижні…',
        confirmText: 'Завершити прийом',
        multiline: true,
      });
      if (notes === false) return;
      updated = await api.post(`/appointments/${appt.id}/complete`, notes ? { notes } : {});
      toast('Прийом завершено');
    } else if (action === 'no_show') {
      const ok = await confirmDialog({ title: 'Неявка пацієнта', message: `Позначити, що ${appt.patient_name} не з'явився на прийом ${when}?`, confirmText: "Так, не з'явився" });
      if (!ok) return;
      updated = await api.post(`/appointments/${appt.id}/no-show`);
      toast('Неявку зафіксовано', 'info');
    } else if (action === 'cancel') {
      const reason = await promptDialog({
        title: 'Скасування запису',
        message: `Скасувати запис на ${when}? Час знову стане доступним для інших пацієнтів.`,
        label: "Причина (необов'язково)",
        confirmText: 'Скасувати запис',
        danger: true,
      });
      if (reason === false) return;
      updated = await api.post(`/appointments/${appt.id}/cancel`, reason ? { reason } : {});
      toast('Запис скасовано', 'info');
    }
    if (onChange) onChange(updated);
  } catch (e) {
    toast(e.message, 'error');
  }
}

export function appointmentActions(appt, { onChange, only = null, size = 'btn-sm' } = {}) {
  const actions = (appt.allowed_actions || []).filter((a) => ACTION_META[a] && (!only || only.includes(a)));
  if (!actions.length) return null;
  return h('div', { class: 'actions' }, actions.map((a) => {
    const meta = ACTION_META[a];
    return h('button', { type: 'button', class: `btn ${size} ${meta.variant}`, onclick: () => runAction(appt, a, onChange) }, icon(meta.icon, 15), meta.label);
  }));
}

/** Картка запису для кабінету пацієнта. */
export function appointmentCard(appt, { onChange } = {}) {
  const d = parseLocal(appt.starts_at);
  return h('article', { class: `appt-card card status-${appt.status}` },
    h('div', { class: 'appt-date' },
      h('span', { class: 'ad-wd' }, WEEKDAYS_SHORT[apiWeekday(d)]),
      h('span', { class: 'ad-day' }, d.getDate()),
      h('span', { class: 'ad-mon' }, `${fmtMonthShortStr(d)} ${d.getFullYear()}`)),
    h('div', { class: 'appt-main' },
      h('div', { class: 'appt-time' }, icon('clock', 16), `${fmtTime(appt.starts_at)} – ${fmtTime(appt.ends_at)}`, h('span', { class: 'muted' }, ` · ${relativeDay(appt.starts_at)}`)),
      h('h3', {}, appt.doctor_name),
      h('div', { class: 'meta-row' },
        h('span', {}, icon('stethoscope', 15), appt.specialization_name),
        appt.room ? h('span', {}, icon('door', 15), `Кабінет ${appt.room}`) : null),
      appt.reason ? h('p', { class: 'appt-reason' }, h('b', {}, 'Причина звернення: '), appt.reason) : null,
      appt.doctor_notes ? h('div', { class: 'doctor-notes' }, h('div', { class: 'dn-title' }, icon('file', 15), 'Висновок лікаря'), h('p', {}, appt.doctor_notes)) : null),
    h('div', { class: 'appt-side' }, statusBadge(appt.status), appointmentActions(appt, { onChange, only: ['cancel'] })));
}
