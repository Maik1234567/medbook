import { api } from '../api.js';
import { h, icon, pageHeader, statTile, table, statusBadge, fmtTime, toISODate, addDays, fmtDateLong } from '../ui.js';
import { renderChart } from '../charts.js';

export default async function adminDashboard() {
  const today = toISODate(new Date());
  const [stats, todayList, report] = await Promise.all([
    api.get('/admin/stats'),
    api.get('/admin/appointments', { from: today, to: today }),
    api.get('/reports/appointments-count', { group_by: 'day', from: toISODate(addDays(new Date(), -13)), to: toISODate(addDays(new Date(), 7)) }).catch(() => null),
  ]);

  const tiles = h('div', { class: 'stats-grid' },
    statTile('Patients', stats.patients, 'users', 'teal'),
    statTile('Active doctors', stats.doctors, 'stethoscope', 'blue'),
    statTile('Appointments today', stats.appointments_today, 'calendar', 'violet'),
    statTile('Upcoming appointments', stats.appointments_upcoming, 'clock', 'amber'),
    statTile('Notifications sent', stats.notifications_sent, 'send', 'rose'),
    statTile('New patients this month', stats.new_patients_month, 'heart', 'green'));

  const todaySorted = [...todayList].sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  const quick = [
    ['/admin/appointments', 'New appointment', 'plus'],
    ['/admin/doctors', 'Manage doctors', 'stethoscope'],
    ['/admin/notifications', 'Send reminders', 'bell'],
    ['/admin/reports', 'Reports', 'chart'],
  ];

  return h('div', { class: 'stack-lg' },
    pageHeader('Dashboard', `Today is ${fmtDateLong(today)}`),
    tiles,
    h('div', { class: 'grid-2-1' },
      h('section', { class: 'card' },
        h('div', { class: 'card-head' }, h('h2', { class: 'card-title' }, 'Appointments over the last 2 weeks'), h('a', { href: '#/admin/reports', class: 'link' }, 'All reports', icon('arrowRight', 14))),
        report ? renderChart(report.chart, { width: 640, height: 300 }) : h('p', { class: 'muted' }, 'Report unavailable')),
      h('section', { class: 'card' },
        h('h2', { class: 'card-title' }, 'Quick actions'),
        h('div', { class: 'quick-links' }, quick.map(([href, label, ic]) => h('a', { href: `#${href}`, class: 'quick-link' }, h('span', { class: 'ql-icon' }, icon(ic, 18)), label, icon('chevronRight', 16)))))),
    h('section', { class: 'card' },
      h('div', { class: 'card-head' }, h('h2', { class: 'card-title' }, `Today's appointments (${todaySorted.length})`), h('a', { href: '#/admin/appointments', class: 'link' }, 'All appointments', icon('arrowRight', 14))),
      table([
        { title: 'Time', render: (a) => h('b', {}, `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}`) },
        { title: 'Patient', key: 'patient_name' },
        { title: 'Doctor', render: (a) => h('div', {}, h('div', {}, a.doctor_name), h('div', { class: 'muted small' }, a.specialization_name)) },
        { title: 'Room', render: (a) => a.room || '—' },
        { title: 'Status', render: (a) => statusBadge(a.status) },
      ], todaySorted, { empty: 'No appointments today', emptyIcon: 'calendar', pageSize: 10 })));
}
