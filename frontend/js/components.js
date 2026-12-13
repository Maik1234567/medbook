import { api } from './api.js';
import {
  h, icon, avatar, toast, confirmDialog, promptDialog, statusBadge, loader, emptyState,
  WEEKDAYS, WEEKDAYS_SHORT, addDays, toISODate, apiWeekday, fmtTime, fmtDateTime, parseLocal,
  fmtMonthShortStr, plural, relativeDay, setChildren } from './ui.js';


export function experienceText(years) {
  if (years === null || years === undefined) return 'Experience not specified';
  return `${years} ${plural(years, ['year', 'years'])} of experience`;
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
      doctor.room ? h('span', {}, icon('door', 15), `Room ${doctor.room}`) : null,
      h('span', {}, icon('clock', 15), `${doctor.slot_minutes} min`)),
    doctor.bio ? h('p', { class: 'doctor-bio clamp-3' }, doctor.bio) : null,
    h('div', { class: 'doctor-card-foot' },
      workingDaysChips(doctor.working_hours),
      h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: (e) => { e.stopPropagation(); go(); } }, 'Book', icon('arrowRight', 15))));
}

export function workingHoursTable(workingHours = []) {
  const byDay = new Map(workingHours.map((w) => [w.weekday, w]));
  return h('table', { class: 'hours-table' },
    h('tbody', {}, WEEKDAYS.map((day, i) => {
      const w = byDay.get(i);
      return h('tr', { class: w ? '' : 'off' }, h('td', {}, day), h('td', {}, w ? `${w.start} – ${w.end}` : 'Day off'));
    })));
}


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
        title: works ? '' : 'The doctor does not work on this day',
        onclick: () => selectDate(iso),
      },
      h('span', { class: 'dp-wd' }, WEEKDAYS_SHORT[apiWeekday(d)]),
      h('span', { class: 'dp-day' }, d.getDate()),
      h('span', { class: 'dp-mon' }, fmtMonthShortStr(d)));
    }));
  }

  async function selectDate(iso, autoAdvance = false) {
    selectedDate = iso;
    selectedSlot = null;
    onSelect(null);
    renderDates();
    setChildren(slotsBox, loader('Looking for free time…'));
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
      setChildren(slotsBox, emptyState('The doctor does not see patients on this day', 'calendar'));
      return;
    }
    const free = slots.filter((s) => s.available).length;
    const grid = h('div', { class: 'slot-grid' }, slots.map((slot) => {
      const btn = h('button', {
        type: 'button',
        class: `slot ${slot.available ? '' : 'taken'}`,
        disabled: !slot.available,
        title: slot.available ? `${fmtTime(slot.start)} – ${fmtTime(slot.end)}` : 'Taken',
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
        h('span', { class: free ? 'ok' : 'warn' }, free ? `${free} ${plural(free, ['free slot', 'free slots'])}` : 'No free slots')),
      grid,
      h('div', { class: 'slot-legend' }, h('span', {}, h('i', { class: 'lg-free' }), 'free'), h('span', {}, h('i', { class: 'lg-taken' }), 'taken'), h('span', {}, h('i', { class: 'lg-active' }), 'selected')));
  }

  renderDates();
  const firstWorking = dates.find((d) => workDays.has(apiWeekday(d)));
  if (firstWorking) selectDate(toISODate(firstWorking), true);
  else setChildren(slotsBox, emptyState("The doctor's working hours have not been set yet", 'calendar'));

  return {
    el: h('div', { class: 'slot-picker' }, dateStrip, slotsBox),
    get selected() { return selectedSlot; },
    reload: () => selectedDate && selectDate(selectedDate),
  };
}


const ACTION_META = {
  confirm: { label: 'Confirm', variant: 'btn-primary', icon: 'check' },
  complete: { label: 'Complete', variant: 'btn-success', icon: 'check' },
  no_show: { label: 'No-show', variant: 'btn-warning', icon: 'x' },
  cancel: { label: 'Cancel', variant: 'btn-outline-danger', icon: 'x' },
};

async function runAction(appt, action, onChange) {
  const when = fmtDateTime(appt.starts_at);
  try {
    let updated;
    if (action === 'confirm') {
      updated = await api.post(`/appointments/${appt.id}/confirm`);
      toast('Appointment confirmed');
    } else if (action === 'complete') {
      const notes = await promptDialog({
        title: 'Complete appointment',
        message: `${appt.patient_name} · ${when}`,
        label: "Doctor's conclusion and recommendations",
        placeholder: 'For example: tests ordered, follow-up in 2 weeks…',
        confirmText: 'Complete appointment',
        multiline: true,
      });
      if (notes === false) return;
      updated = await api.post(`/appointments/${appt.id}/complete`, notes ? { notes } : {});
      toast('Appointment completed');
    } else if (action === 'no_show') {
      const ok = await confirmDialog({ title: 'Patient no-show', message: `Mark that ${appt.patient_name} did not attend the appointment on ${when}?`, confirmText: 'Yes, no-show' });
      if (!ok) return;
      updated = await api.post(`/appointments/${appt.id}/no-show`);
      toast('No-show recorded', 'info');
    } else if (action === 'cancel') {
      const reason = await promptDialog({
        title: 'Cancel appointment',
        message: `Cancel the appointment on ${when}? The time will become available to other patients again.`,
        label: 'Reason (optional)',
        confirmText: 'Cancel appointment',
        danger: true,
      });
      if (reason === false) return;
      updated = await api.post(`/appointments/${appt.id}/cancel`, reason ? { reason } : {});
      toast('Appointment cancelled', 'info');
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
        appt.room ? h('span', {}, icon('door', 15), `Room ${appt.room}`) : null),
      appt.reason ? h('p', { class: 'appt-reason' }, h('b', {}, 'Reason for visit: '), appt.reason) : null,
      appt.doctor_notes ? h('div', { class: 'doctor-notes' }, h('div', { class: 'dn-title' }, icon('file', 15), "Doctor's conclusion"), h('p', {}, appt.doctor_notes)) : null),
    h('div', { class: 'appt-side' }, statusBadge(appt.status), appointmentActions(appt, { onChange, only: ['cancel'] })));
}
