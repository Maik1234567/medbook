// Адмін: звіти (кількість прийомів, завантаженість лікарів, нові пацієнти) з графіками та експортом CSV.
import { api } from '../api.js';
import { h, icon, pageHeader, tabs, loader, errorBox, toast, toISODate, addDays, fmtDate, table, setChildren } from '../ui.js';
import { renderChart } from '../charts.js';

const REPORTS = {
  'appointments-count': {
    title: 'Кількість прийомів',
    description: 'Скільки записів створено на прийом за день, місяць або в розрізі лікарів, з розбивкою за статусами.',
    groupBy: [['day', 'По днях'], ['month', 'По місяцях'], ['doctor', 'По лікарях']],
    defaults: () => ({ from: toISODate(addDays(new Date(), -30)), to: toISODate(addDays(new Date(), 14)), group_by: 'day' }),
  },
  'doctor-workload': {
    title: 'Завантаженість лікарів',
    description: 'Співвідношення зайнятих слотів до доступних за графіком роботи кожного лікаря.',
    groupBy: null,
    defaults: () => ({ from: toISODate(addDays(new Date(), -30)), to: toISODate(addDays(new Date(), 14)) }),
  },
  'new-patients': {
    title: 'Нові пацієнти',
    description: 'Динаміка реєстрацій нових пацієнтів у системі.',
    groupBy: [['month', 'По місяцях'], ['day', 'По днях']],
    defaults: () => ({ from: toISODate(addDays(new Date(), -180)), to: toISODate(new Date()), group_by: 'month' }),
  },
};

const SUMMARY_LABELS = {
  total: 'Усього',
  completed: 'Відбулося',
  cancelled: 'Скасовано',
  no_show: 'Неявок',
  upcoming: 'Заплановано',
  scheduled: 'Заплановано',
  confirmed: 'Підтверджено',
  active: 'Активних',
  doctors: 'Лікарів',
  patients: 'Пацієнтів',
  new_patients: 'Нових пацієнтів',
  total_patients: 'Усього пацієнтів',
  average_load: 'Середня завантаженість',
  avg_load: 'Середня завантаженість',
  avg_load_pct: 'Середня завантаженість',
  average_load_pct: 'Середня завантаженість',
  booked_slots: 'Зайнято слотів',
  available_slots: 'Доступно слотів',
  total_slots: 'Слотів за графіком',
  busiest_doctor: 'Найзавантаженіший',
  peak: 'Пік',
  peak_label: 'Пік',
  average: 'У середньому',
  average_per_period: 'У середньому за період',
  periods: 'Періодів',
  completion_rate: 'Частка тих, що відбулися',
  no_show_rate: 'Частка неявок',
  attendance_pct: 'Явка пацієнтів',
  avg_workload_pct: 'Середня завантаженість',
  busiest: 'Найзавантаженіший лікар',
  total_booked: 'Зайнято слотів',
  total_capacity: 'Слотів у графіку',
  avg_per_period: 'У середньому за період',
};
const SUMMARY_ORDER = ['total', 'completed', 'upcoming', 'cancelled', 'no_show', 'attendance_pct', 'avg_workload_pct', 'total_booked', 'total_capacity', 'busiest', 'new_patients', 'avg_per_period', 'total_patients'];
const TONES = ['teal', 'blue', 'green', 'amber', 'rose', 'violet', 'slate'];

function isPercentKey(key) {
  return /pct|percent|rate|load/.test(key);
}

function formatValue(key, value) {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'number') {
    const v = Number.isInteger(value) ? value : value.toFixed(1);
    return isPercentKey(key) && !String(v).includes('%') ? `${v}%` : v;
  }
  return String(value);
}

export default async function adminReports({ query }) {
  let current = REPORTS[query.report] ? query.report : 'appointments-count';
  let params = REPORTS[current].defaults();
  const body = h('div', { class: 'stack-lg' });
  const controls = h('div', { class: 'report-controls card' });
  const description = h('p', { class: 'muted' });

  function renderControls() {
    const cfg = REPORTS[current];
    description.textContent = cfg.description;
    const fromI = h('input', { type: 'date', class: 'input', value: params.from });
    const toI = h('input', { type: 'date', class: 'input', value: params.to });
    const groupSel = cfg.groupBy ? h('select', { class: 'input', value: params.group_by }, cfg.groupBy.map(([v, l]) => h('option', { value: v }, l))) : null;
    const apply = () => {
      params = { ...params, from: fromI.value, to: toI.value };
      if (groupSel) params.group_by = groupSel.value;
      load();
    };
    [fromI, toI, groupSel].forEach((el) => el && el.addEventListener('change', apply));
    const csvBtn = h('button', { type: 'button', class: 'btn btn-outline' }, icon('download', 16), 'Експорт CSV');
    csvBtn.addEventListener('click', async () => {
      csvBtn.disabled = true;
      try {
        await api.download(`/reports/${current}`, { ...params, format: 'csv' }, `${current}_${params.from}_${params.to}.csv`);
        toast('CSV-файл завантажено');
      } catch (e) {
        toast(e.message, 'error');
      } finally {
        csvBtn.disabled = false;
      }
    });
    setChildren(controls, 
      h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Період з'), fromI),
      h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'по'), toI),
      groupSel ? h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Групування'), groupSel) : null,
      h('div', { class: 'filters-end' },
        h('button', { type: 'button', class: 'btn btn-primary', onclick: apply }, icon('refresh', 16), 'Сформувати'),
        csvBtn));
  }

  async function load() {
    setChildren(body, loader('Формуємо звіт…'));
    try {
      const report = await api.get(`/reports/${current}`, params);
      const rank = (k) => { const i = SUMMARY_ORDER.indexOf(k); return i === -1 ? 99 : i; };
      const summary = Object.entries(report.summary || {}).sort((a, b) => rank(a[0]) - rank(b[0]));
      const columns = report.columns || [];
      setChildren(body, 
        summary.length ? h('div', { class: 'kpi-row' }, summary.map(([key, value], i) => h('div', { class: `kpi tone-${TONES[i % TONES.length]} ${typeof value === 'string' && value.length > 12 ? 'long' : ''}` },
          h('div', { class: 'kpi-value' }, formatValue(key, value)),
          h('div', { class: 'kpi-label' }, SUMMARY_LABELS[key] || key)))) : null,
        h('section', { class: 'card' },
          h('div', { class: 'card-head' },
            h('h2', { class: 'card-title' }, report.title || REPORTS[current].title),
            h('span', { class: 'muted small' }, `${fmtDate(report.params?.from || params.from)} — ${fmtDate(report.params?.to || params.to)}`)),
          renderChart(report.chart)),
        h('section', { class: 'card' },
          h('h2', { class: 'card-title' }, 'Дані звіту'),
          table(columns.map((c) => {
            const textual = c.key === 'label' || typeof (report.rows[0] || {})[c.key] === 'string';
            return { title: c.title, class: c.key === 'label' ? 'col-name' : textual ? '' : 'num', render: (row) => (c.key === 'label' ? h('b', {}, row.label) : formatValue(c.key, row[c.key])) };
          }), report.rows || [], { empty: 'Немає даних за обраний період', emptyIcon: 'chart', pageSize: 15 })));
    } catch (e) {
      setChildren(body, errorBox(e));
    }
  }

  const tabBar = tabs(Object.entries(REPORTS).map(([k, v]) => [k, v.title]), current, (next) => {
    current = next;
    params = REPORTS[current].defaults();
    history.replaceState(null, '', `#/admin/reports?report=${current}`);
    renderControls();
    load();
  });

  renderControls();
  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Звіти', 'Аналітика роботи клініки за обраний період'),
    tabBar,
    description,
    controls,
    body);
}
