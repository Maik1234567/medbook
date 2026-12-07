// Адмін-панель: ключові показники, записи на сьогодні, динаміка за 2 тижні.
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
    statTile('Пацієнтів', stats.patients, 'users', 'teal'),
    statTile('Активних лікарів', stats.doctors, 'stethoscope', 'blue'),
    statTile('Прийомів сьогодні', stats.appointments_today, 'calendar', 'violet'),
    statTile('Майбутніх записів', stats.appointments_upcoming, 'clock', 'amber'),
    statTile('Надіслано сповіщень', stats.notifications_sent, 'send', 'rose'),
    statTile('Нових пацієнтів за місяць', stats.new_patients_month, 'heart', 'green'));

  const todaySorted = [...todayList].sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  const quick = [
    ['/admin/appointments', 'Новий запис', 'plus'],
    ['/admin/doctors', 'Керувати лікарями', 'stethoscope'],
    ['/admin/notifications', 'Надіслати нагадування', 'bell'],
    ['/admin/reports', 'Звіти', 'chart'],
  ];

  return h('div', { class: 'stack-lg' },
    pageHeader('Дашборд', `Сьогодні ${fmtDateLong(today)}`),
    tiles,
    h('div', { class: 'grid-2-1' },
      h('section', { class: 'card' },
        h('div', { class: 'card-head' }, h('h2', { class: 'card-title' }, 'Записи за останні 2 тижні'), h('a', { href: '#/admin/reports', class: 'link' }, 'Усі звіти', icon('arrowRight', 14))),
        report ? renderChart(report.chart, { width: 640, height: 300 }) : h('p', { class: 'muted' }, 'Звіт недоступний')),
      h('section', { class: 'card' },
        h('h2', { class: 'card-title' }, 'Швидкі дії'),
        h('div', { class: 'quick-links' }, quick.map(([href, label, ic]) => h('a', { href: `#${href}`, class: 'quick-link' }, h('span', { class: 'ql-icon' }, icon(ic, 18)), label, icon('chevronRight', 16)))))),
    h('section', { class: 'card' },
      h('div', { class: 'card-head' }, h('h2', { class: 'card-title' }, `Прийоми сьогодні (${todaySorted.length})`), h('a', { href: '#/admin/appointments', class: 'link' }, 'Усі записи', icon('arrowRight', 14))),
      table([
        { title: 'Час', render: (a) => h('b', {}, `${fmtTime(a.starts_at)}–${fmtTime(a.ends_at)}`) },
        { title: 'Пацієнт', key: 'patient_name' },
        { title: 'Лікар', render: (a) => h('div', {}, h('div', {}, a.doctor_name), h('div', { class: 'muted small' }, a.specialization_name)) },
        { title: 'Кабінет', render: (a) => a.room || '—' },
        { title: 'Статус', render: (a) => statusBadge(a.status) },
      ], todaySorted, { empty: 'Сьогодні записів немає', emptyIcon: 'calendar', pageSize: 10 })));
}
