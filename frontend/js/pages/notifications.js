// Сповіщення користувача (email, SMS, у кабінеті).
import { api } from '../api.js';
import { h, icon, emptyState, pageHeader, channelBadge, fmtDateTime, EVENT_LABELS, CHANNEL_ICONS } from '../ui.js';

export default async function notifications() {
  const items = await api.get('/me/notifications');
  const sorted = [...items].sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)) || b.id - a.id);

  const content = sorted.length
    ? h('div', { class: 'notif-list card' }, sorted.map((n) => h('article', { class: `notif ${n.status === 'failed' ? 'failed' : ''}` },
      h('span', { class: `notif-icon ch-${n.channel}` }, icon(CHANNEL_ICONS[n.channel] || 'bell', 18)),
      h('div', { class: 'notif-body' },
        h('div', { class: 'notif-top' },
          h('b', {}, n.subject || EVENT_LABELS[n.event] || 'Сповіщення'),
          h('span', { class: 'muted small' }, fmtDateTime(n.created_at))),
        h('p', {}, n.body),
        h('div', { class: 'notif-meta' },
          channelBadge(n.channel),
          n.event ? h('span', { class: 'chip' }, EVENT_LABELS[n.event] || n.event) : null,
          n.status === 'failed' ? h('span', { class: 'chip chip-failed' }, 'Не доставлено') : null)))))
    : emptyState('Сповіщень поки немає. Тут з’являтимуться підтвердження записів і нагадування.', 'bell');

  return h('div', { class: 'container page narrow' },
    pageHeader('Сповіщення', 'Підтвердження, нагадування та зміни ваших записів'),
    content);
}
