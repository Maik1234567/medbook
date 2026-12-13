import { api } from '../api.js';
import { h, icon, pageHeader, tabs, loader, errorBox, toast, toISODate, addDays, fmtDate, table, setChildren } from '../ui.js';
import { renderChart } from '../charts.js';

const REPORTS = {
  'appointments-count': {
    title: 'Number of appointments',
    description: 'How many appointments were booked per day, month or doctor, broken down by status.',
    groupBy: [['day', 'By day'], ['month', 'By month'], ['doctor', 'By doctor']],
    defaults: () => ({ from: toISODate(addDays(new Date(), -30)), to: toISODate(addDays(new Date(), 14)), group_by: 'day' }),
  },
  'doctor-workload': {
    title: 'Doctor workload',
    description: "Ratio of booked slots to the slots available in each doctor's working hours.",
    groupBy: null,
    defaults: () => ({ from: toISODate(addDays(new Date(), -30)), to: toISODate(addDays(new Date(), 14)) }),
  },
  'new-patients': {
    title: 'New patients',
    description: 'New patient registrations in the system over time.',
    groupBy: [['month', 'By month'], ['day', 'By day']],
    defaults: () => ({ from: toISODate(addDays(new Date(), -180)), to: toISODate(new Date()), group_by: 'month' }),
  },
};

const SUMMARY_LABELS = {
  total: 'Total',
  completed: 'Completed',
  cancelled: 'Cancelled',
  no_show: 'No-shows',
  upcoming: 'Scheduled',
  scheduled: 'Scheduled',
  confirmed: 'Confirmed',
  active: 'Active',
  doctors: 'Doctors',
  patients: 'Patients',
  new_patients: 'New patients',
  total_patients: 'Total patients',
  average_load: 'Average workload',
  avg_load: 'Average workload',
  avg_load_pct: 'Average workload',
  average_load_pct: 'Average workload',
  booked_slots: 'Booked slots',
  available_slots: 'Available slots',
  total_slots: 'Slots in schedule',
  busiest_doctor: 'Busiest',
  peak: 'Peak',
  peak_label: 'Peak',
  average: 'Average',
  average_per_period: 'Average per period',
  periods: 'Periods',
  completion_rate: 'Completion rate',
  no_show_rate: 'No-show rate',
  attendance_pct: 'Patient attendance',
  avg_workload_pct: 'Average workload',
  busiest: 'Busiest doctor',
  total_booked: 'Booked slots',
  total_capacity: 'Slots in schedule',
  avg_per_period: 'Average per period',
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
    const csvBtn = h('button', { type: 'button', class: 'btn btn-outline' }, icon('download', 16), 'Export CSV');
    csvBtn.addEventListener('click', async () => {
      csvBtn.disabled = true;
      try {
        await api.download(`/reports/${current}`, { ...params, format: 'csv' }, `${current}_${params.from}_${params.to}.csv`);
        toast('CSV file downloaded');
      } catch (e) {
        toast(e.message, 'error');
      } finally {
        csvBtn.disabled = false;
      }
    });
    setChildren(controls,
      h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Period from'), fromI),
      h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'to'), toI),
      groupSel ? h('label', { class: 'field inline' }, h('span', { class: 'field-label' }, 'Grouping'), groupSel) : null,
      h('div', { class: 'filters-end' },
        h('button', { type: 'button', class: 'btn btn-primary', onclick: apply }, icon('refresh', 16), 'Generate'),
        csvBtn));
  }

  async function load() {
    setChildren(body, loader('Generating report…'));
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
          h('h2', { class: 'card-title' }, 'Report data'),
          table(columns.map((c) => {
            const textual = c.key === 'label' || typeof (report.rows[0] || {})[c.key] === 'string';
            return { title: c.title, class: c.key === 'label' ? 'col-name' : textual ? '' : 'num', render: (row) => (c.key === 'label' ? h('b', {}, row.label) : formatValue(c.key, row[c.key])) };
          }), report.rows || [], { empty: 'No data for the selected period', emptyIcon: 'chart', pageSize: 15 })));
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
    pageHeader('Reports', 'Clinic performance analytics for the selected period'),
    tabBar,
    description,
    controls,
    body);
}
