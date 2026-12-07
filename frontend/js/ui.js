// UI-утиліти: DOM-хелпер h(), тости, модальні вікна, бейджі, форматери дат.
import { icon } from './icons.js';

export { icon };

/* ----------------------------- DOM helper ----------------------------- */

const PROP_ATTRS = new Set(['checked', 'selected', 'disabled', 'readOnly', 'required', 'multiple', 'hidden']);

/** Створює DOM-елемент: h('div', {class: 'card', onclick: fn}, child1, 'text', [child2]). */
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  let deferredValue;
  if (attrs) {
    for (const [key, value] of Object.entries(attrs)) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'class' || key === 'className') el.className = value;
      else if (key === 'style' && typeof value === 'object') Object.assign(el.style, value);
      else if (key === 'dataset') Object.assign(el.dataset, value);
      else if (key === 'html') el.innerHTML = value;
      else if (key === 'value') deferredValue = value;
      else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value);
      else if (PROP_ATTRS.has(key)) el[key] = Boolean(value);
      else el.setAttribute(key, value === true ? '' : value);
    }
  }
  append(el, children);
  if (deferredValue !== undefined) el.value = deferredValue;
  return el;
}

function append(parent, children) {
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    if (Array.isArray(child)) append(parent, child);
    else if (child instanceof Node) parent.appendChild(child);
    else parent.appendChild(document.createTextNode(String(child)));
  }
}

/** replaceChildren без «null»/«false» у DOM (рідний replaceChildren перетворює null на текст). */
export function setChildren(el, ...children) {
  const flat = [];
  const walk = (list) => list.forEach((c) => {
    if (c === null || c === undefined || c === false) return;
    if (Array.isArray(c)) walk(c);
    else flat.push(c);
  });
  walk(children);
  el.replaceChildren(...flat);
  return el;
}

export function debounce(fn, ms = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

/* ----------------------------- Labels ----------------------------- */

export const STATUS_LABELS = {
  scheduled: 'Заплановано',
  confirmed: 'Підтверджено',
  completed: 'Відбувся',
  cancelled: 'Скасовано',
  no_show: "Не з'явився",
};

export const CHANNEL_LABELS = { email: 'Email', sms: 'SMS', in_app: 'У кабінеті' };
export const CHANNEL_ICONS = { email: 'mail', sms: 'sms', in_app: 'bell' };
export const PREFERRED_CHANNEL_LABELS = { email: 'Email', sms: 'SMS', both: 'Email і SMS' };
export const ROLE_LABELS = { patient: 'Пацієнт', doctor: 'Лікар', admin: 'Адміністратор', guest: 'Гість' };

export const EVENT_LABELS = {
  appointment_booked: 'Новий запис',
  appointment_cancelled: 'Скасування запису',
  appointment_confirmed: 'Підтвердження запису',
  appointment_completed: 'Прийом завершено',
  appointment_no_show: 'Неявка пацієнта',
  appointment_reminder: 'Нагадування',
  appointment_reminder_due: 'Нагадування',
  reminder: 'Нагадування',
  patient_registered: 'Реєстрація пацієнта',
};

export const WEEKDAYS = ['Понеділок', 'Вівторок', 'Середа', 'Четвер', "П'ятниця", 'Субота', 'Неділя'];
export const WEEKDAYS_SHORT = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Нд'];

export function statusBadge(status) {
  return h('span', { class: `badge badge-${status}` }, h('span', { class: 'dot' }), STATUS_LABELS[status] || status);
}

export function channelBadge(channel) {
  return h('span', { class: `chip chip-${channel}` }, icon(CHANNEL_ICONS[channel] || 'bell', 14), CHANNEL_LABELS[channel] || channel);
}

export function activeBadge(isActive) {
  return isActive
    ? h('span', { class: 'badge badge-active' }, h('span', { class: 'dot' }), 'Активний')
    : h('span', { class: 'badge badge-inactive' }, h('span', { class: 'dot' }), 'Неактивний');
}

/* ----------------------------- Dates ----------------------------- */

const pad = (n) => String(n).padStart(2, '0');

/** Date → 'YYYY-MM-DD' у локальному часі. */
export function toISODate(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** 'YYYY-MM-DD' або 'YYYY-MM-DDTHH:MM' → Date у локальному часі. */
export function parseLocal(value) {
  if (!value) return null;
  const [d, t = '00:00'] = String(value).split('T');
  const [y, m, day] = d.split('-').map(Number);
  const [hh, mm] = t.split(':').map(Number);
  return new Date(y, (m || 1) - 1, day || 1, hh || 0, mm || 0);
}

export function addDays(date, days) {
  const copy = new Date(date);
  copy.setDate(copy.getDate() + days);
  return copy;
}

/** Номер дня тижня в API: 0 = понеділок … 6 = неділя. */
export function apiWeekday(date) {
  return (date.getDay() + 6) % 7;
}

const fmtLong = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'long', year: 'numeric' });
const fmtDayMonth = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'long' });
const fmtMonthShort = new Intl.DateTimeFormat('uk-UA', { month: 'short' });
const fmtWeekday = new Intl.DateTimeFormat('uk-UA', { weekday: 'long' });
const fmtShort = new Intl.DateTimeFormat('uk-UA', { day: '2-digit', month: '2-digit', year: 'numeric' });

export function fmtDate(value) {
  const d = parseLocal(value);
  return d ? fmtShort.format(d) : '—';
}
export function fmtDateLong(value) {
  const d = parseLocal(value);
  return d ? fmtLong.format(d) : '—';
}
export function fmtDayMonthStr(value) {
  const d = value instanceof Date ? value : parseLocal(value);
  return d ? fmtDayMonth.format(d) : '—';
}
export function fmtWeekdayStr(value) {
  const d = value instanceof Date ? value : parseLocal(value);
  if (!d) return '';
  const s = fmtWeekday.format(d);
  return s.charAt(0).toUpperCase() + s.slice(1);
}
export function fmtMonthShortStr(value) {
  const d = value instanceof Date ? value : parseLocal(value);
  return d ? fmtMonthShort.format(d).replace('.', '') : '';
}
export function fmtTime(value) {
  if (!value) return '';
  const t = String(value).split('T')[1] || String(value);
  return t.slice(0, 5);
}
export function fmtDateTime(value) {
  if (!value) return '—';
  return `${fmtDate(value)}, ${fmtTime(value)}`;
}
export function relativeDay(value) {
  const d = parseLocal(value);
  if (!d) return '';
  const today = parseLocal(toISODate(new Date()));
  const diff = Math.round((parseLocal(toISODate(d)) - today) / 86400000);
  if (diff === 0) return 'Сьогодні';
  if (diff === 1) return 'Завтра';
  if (diff === -1) return 'Вчора';
  return fmtWeekdayStr(d);
}

/** Українська множина: plural(5, ['рік', 'роки', 'років']). */
export function plural(n, forms) {
  const abs = Math.abs(n) % 100;
  const last = abs % 10;
  if (abs > 10 && abs < 20) return forms[2];
  if (last > 1 && last < 5) return forms[1];
  if (last === 1) return forms[0];
  return forms[2];
}

/* ----------------------------- Building blocks ----------------------------- */

const AVATAR_COLORS = ['#0f766e', '#2563eb', '#7c3aed', '#db2777', '#ea580c', '#0891b2', '#4f46e5', '#059669'];

export function initials(name = '') {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  return ((parts[0] || '?')[0] + (parts[1] ? parts[1][0] : '')).toUpperCase();
}

export function avatar(name, size = 'md') {
  let hash = 0;
  for (const ch of name || '') hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  const color = AVATAR_COLORS[hash % AVATAR_COLORS.length];
  return h('span', { class: `avatar avatar-${size}`, style: { background: color }, 'aria-hidden': 'true' }, initials(name));
}

export function loader(text = 'Завантаження…') {
  return h('div', { class: 'loader' }, h('span', { class: 'spinner' }), h('span', {}, text));
}

export function emptyState(text, iconName = 'inbox', action = null) {
  return h('div', { class: 'empty' }, h('div', { class: 'empty-icon' }, icon(iconName, 28)), h('p', {}, text), action);
}

export function errorBox(error) {
  return h('div', { class: 'alert alert-error' }, icon('alert', 18), h('span', {}, error?.message || 'Сталася помилка'));
}

export function pageHeader(title, subtitle, ...actions) {
  return h('div', { class: 'page-header' },
    h('div', {}, h('h1', {}, title), subtitle ? h('p', { class: 'muted' }, subtitle) : null),
    actions.length ? h('div', { class: 'page-actions' }, actions) : null);
}

export function field(label, control, hint) {
  return h('label', { class: 'field' }, h('span', { class: 'field-label' }, label), control, hint ? h('span', { class: 'field-hint' }, hint) : null);
}

export function button(label, attrs = {}, iconName = null) {
  const { variant = 'btn-primary', ...rest } = attrs;
  return h('button', { type: 'button', class: `btn ${variant}`, ...rest }, iconName ? icon(iconName, 16) : null, label);
}

export function statTile(label, value, iconName = 'chart', tone = 'teal', hint = null) {
  return h('div', { class: `stat-tile tone-${tone}` },
    h('div', { class: 'stat-icon' }, icon(iconName, 22)),
    h('div', {},
      h('div', { class: 'stat-value' }, value ?? '—'),
      h('div', { class: 'stat-label' }, label),
      hint ? h('div', { class: 'stat-hint' }, hint) : null));
}

export function tabs(items, active, onChange) {
  const bar = h('div', { class: 'tabs', role: 'tablist' });
  const render = (current) => {
    setChildren(bar, ...items.map(([key, label]) => h('button', {
      type: 'button', role: 'tab', class: `tab ${key === current ? 'active' : ''}`,
      'aria-selected': key === current ? 'true' : 'false',
      onclick: () => { render(key); onChange(key); },
    }, label)));
  };
  render(active);
  return bar;
}

/**
 * Таблиця: columns = [{title, render(row) | key, class}].
 * pageSize — показувати рядки порціями з кнопкою «Показати ще».
 */
export function table(columns, rows, { empty = 'Даних немає', emptyIcon = 'inbox', pageSize = 0 } = {}) {
  if (!rows.length) return emptyState(empty, emptyIcon);
  const renderRow = (row) => h('tr', {}, columns.map((c) => h('td', { class: c.class || '' }, c.render ? c.render(row) : (row[c.key] ?? '—'))));
  const step = pageSize > 0 ? pageSize : rows.length;
  let shown = Math.min(step, rows.length);
  const tbody = h('tbody', {}, rows.slice(0, shown).map(renderRow));
  const more = h('div', { class: 'table-more' });
  const renderMore = () => {
    const left = rows.length - shown;
    setChildren(more, left > 0
      ? h('button', {
        type: 'button',
        class: 'btn btn-outline btn-sm',
        onclick: () => {
          const next = rows.slice(shown, shown + step);
          next.forEach((row) => tbody.appendChild(renderRow(row)));
          shown += next.length;
          renderMore();
        },
      }, `Показати ще (залишилось ${left})`)
      : '');
    more.hidden = left <= 0;
  };
  renderMore();
  return h('div', { class: 'table-wrap' },
    h('table', { class: 'table' },
      h('thead', {}, h('tr', {}, columns.map((c) => h('th', { class: c.class || '' }, c.title)))),
      tbody),
    more);
}

/* ----------------------------- Toasts ----------------------------- */

export function toast(message, type = 'success', timeout = 3800) {
  const root = document.getElementById('toasts');
  const iconName = type === 'error' ? 'alert' : type === 'info' ? 'info' : 'check';
  const node = h('div', { class: `toast toast-${type}`, role: 'status' }, icon(iconName, 18), h('span', {}, message));
  root.appendChild(node);
  requestAnimationFrame(() => node.classList.add('show'));
  setTimeout(() => {
    node.classList.remove('show');
    setTimeout(() => node.remove(), 300);
  }, timeout);
}

/* ----------------------------- Modals ----------------------------- */

/**
 * Відкриває модальне вікно.
 * actions: [{label, variant, onClick: async (close) => boolean|void}] — якщо onClick повертає false, вікно лишається відкритим.
 */
export function openModal({ title, body, actions = [], size = 'md', onClose } = {}) {
  const root = document.getElementById('modal-root');
  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    overlay.classList.remove('show');
    document.removeEventListener('keydown', onKey);
    setTimeout(() => overlay.remove(), 180);
    onClose?.();
  };
  const onKey = (e) => { if (e.key === 'Escape') close(); };
  const footer = h('div', { class: 'modal-footer' }, actions.map((a) => {
    const btn = h('button', { type: 'button', class: `btn ${a.variant || 'btn-primary'}` }, a.label);
    btn.addEventListener('click', async () => {
      if (!a.onClick) return close();
      btn.disabled = true;
      try {
        const result = await a.onClick(close);
        if (result !== false) close();
      } finally {
        btn.disabled = false;
      }
    });
    return btn;
  }));
  const dialog = h('div', { class: `modal modal-${size}`, role: 'dialog', 'aria-modal': 'true' },
    h('div', { class: 'modal-header' }, h('h2', {}, title), h('button', { type: 'button', class: 'icon-btn', 'aria-label': 'Закрити', onclick: close }, icon('x', 18))),
    h('div', { class: 'modal-body' }, body),
    actions.length ? footer : null);
  const overlay = h('div', { class: 'modal-overlay', onmousedown: (e) => { if (e.target === overlay) close(); } }, dialog);
  root.appendChild(overlay);
  document.addEventListener('keydown', onKey);
  requestAnimationFrame(() => overlay.classList.add('show'));
  const firstInput = dialog.querySelector('input, textarea, select');
  if (firstInput) setTimeout(() => firstInput.focus(), 50);
  return { close, dialog };
}

/** Діалог підтвердження → Promise<boolean>. */
export function confirmDialog({ title = 'Підтвердження', message, confirmText = 'Підтвердити', cancelText = 'Скасувати', danger = false }) {
  return new Promise((resolve) => {
    let answered = false;
    openModal({
      title,
      size: 'sm',
      body: h('p', { class: 'dialog-text' }, message),
      onClose: () => { if (!answered) resolve(false); },
      actions: [
        { label: cancelText, variant: 'btn-ghost', onClick: () => { answered = true; resolve(false); } },
        { label: confirmText, variant: danger ? 'btn-danger' : 'btn-primary', onClick: () => { answered = true; resolve(true); } },
      ],
    });
  });
}

/** Діалог з полем вводу → Promise<string|false>. */
export function promptDialog({ title, message, label, placeholder = '', confirmText = 'Зберегти', danger = false, multiline = false, required = false }) {
  return new Promise((resolve) => {
    let answered = false;
    const control = multiline
      ? h('textarea', { class: 'input', rows: 4, placeholder })
      : h('input', { class: 'input', placeholder });
    const err = h('div', { class: 'field-error' });
    openModal({
      title,
      body: h('div', { class: 'stack' }, message ? h('p', { class: 'dialog-text' }, message) : null, field(label, control), err),
      onClose: () => { if (!answered) resolve(false); },
      actions: [
        { label: 'Скасувати', variant: 'btn-ghost', onClick: () => { answered = true; resolve(false); } },
        {
          label: confirmText,
          variant: danger ? 'btn-danger' : 'btn-primary',
          onClick: () => {
            const value = control.value.trim();
            if (required && !value) { err.textContent = 'Заповніть це поле'; return false; }
            answered = true;
            resolve(value);
            return true;
          },
        },
      ],
    });
  });
}

/** Зчитує значення форми в об'єкт (порожні рядки → null). */
export function readForm(form) {
  const data = {};
  for (const el of form.elements) {
    if (!el.name) continue;
    if (el.type === 'checkbox') data[el.name] = el.checked;
    else if (el.type === 'radio') { if (el.checked) data[el.name] = el.value; }
    else if (el.type === 'number') data[el.name] = el.value === '' ? null : Number(el.value);
    else data[el.name] = el.value.trim() === '' ? null : el.value.trim();
  }
  return data;
}
