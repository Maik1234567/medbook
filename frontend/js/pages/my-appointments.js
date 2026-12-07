// Кабінет пацієнта: майбутні записи та історія прийомів.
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
        statTile('Майбутні прийоми', count((a) => ['scheduled', 'confirmed'].includes(a.status)), 'calendar', 'teal'),
        statTile('Відбулися', count((a) => a.status === 'completed'), 'check', 'green'),
        statTile('Скасовані', count((a) => a.status === 'cancelled'), 'x', 'slate'),
        statTile('Усього записів', all.length, 'list', 'blue'));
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
          scope === 'upcoming' ? 'У вас немає запланованих прийомів' : 'Історія прийомів поки порожня',
          'calendar',
          scope === 'upcoming' ? h('a', { href: '#/doctors', class: 'btn btn-primary' }, icon('plus', 16), 'Записатися до лікаря') : null));
        return;
      }
      setChildren(list, ...items.map((a) => appointmentCard(a, { onChange: () => { load(); loadStats(); } })));
    } catch (e) {
      setChildren(list, errorBox(e));
    }
  }

  const tabBar = tabs([['upcoming', 'Майбутні'], ['past', 'Історія']], scope, (next) => {
    scope = next;
    history.replaceState(null, '', `#/my/appointments${scope === 'past' ? '?scope=past' : ''}`);
    load();
  });

  loadStats();
  load();

  return h('div', { class: 'container page' },
    pageHeader('Мої записи', 'Керуйте майбутніми візитами та переглядайте висновки лікарів',
      h('a', { href: '#/doctors', class: 'btn btn-primary' }, icon('plus', 16), 'Новий запис')),
    statsRow,
    tabBar,
    list);
}
