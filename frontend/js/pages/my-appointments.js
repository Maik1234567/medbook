import { api } from '../api.js';
import { h, icon, loader, emptyState, errorBox, pageHeader, tabs, statTile, setChildren } from '../ui.js';
import { appointmentCard } from '../components.js';

export default async function myAppointments({ query }) {
  let scope = query.scope === 'past' ? 'past' : 'upcoming';
  const list = h('div', { class: 'appt-list' });
  const statsRow = h('div', { class: 'stats-row' });

  async function loadStats() {
    try {
      const all = await api.get('/me/appointments', { scope: 'all' });
      const count = (pred) => all.filter(pred).length;
      setChildren(statsRow,
        statTile('Upcoming appointments', count((a) => ['scheduled', 'confirmed'].includes(a.status)), 'calendar', 'teal'),
        statTile('Completed', count((a) => a.status === 'completed'), 'check', 'green'),
        statTile('Cancelled', count((a) => a.status === 'cancelled'), 'x', 'slate'),
        statTile('Total appointments', all.length, 'list', 'blue'));
    } catch {
      setChildren(statsRow);
    }
  }

  async function load() {
    setChildren(list, loader());
    try {
      const items = await api.get('/me/appointments', { scope });
      if (!items.length) {
        setChildren(list, emptyState(
          scope === 'upcoming' ? 'You have no scheduled appointments' : 'Your appointment history is empty so far',
          'calendar',
          scope === 'upcoming' ? h('a', { href: '#/doctors', class: 'btn btn-primary' }, icon('plus', 16), 'Book a doctor') : null));
        return;
      }
      setChildren(list, ...items.map((a) => appointmentCard(a, { onChange: () => { load(); loadStats(); } })));
    } catch (e) {
      setChildren(list, errorBox(e));
    }
  }

  const tabBar = tabs([['upcoming', 'Upcoming'], ['past', 'History']], scope, (next) => {
    scope = next;
    history.replaceState(null, '', `#/my/appointments${scope === 'past' ? '?scope=past' : ''}`);
    load();
  });

  loadStats();
  load();

  return h('div', { class: 'container page' },
    pageHeader('My appointments', "Manage upcoming visits and read your doctors' conclusions",
      h('a', { href: '#/doctors', class: 'btn btn-primary' }, icon('plus', 16), 'New appointment')),
    statsRow,
    tabBar,
    list);
}
