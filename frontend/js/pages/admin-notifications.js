import { api } from '../api.js';
import { h, icon, pageHeader, table, toast, channelBadge, fmtDateTime, loader, errorBox, EVENT_LABELS, CHANNEL_LABELS, statTile, setChildren } from '../ui.js';

export default async function adminNotifications() {
  let channel = '';
  const holder = h('div', {});
  const statsRow = h('div', { class: 'stats-row' });

  const channelChips = h('div', { class: 'filter-chips' });
  function renderChips() {
    setChildren(channelChips, ...[['', 'All channels'], ...Object.entries(CHANNEL_LABELS)].map(([key, label]) => h('button', {
      type: 'button', class: `filter-chip ${channel === key ? 'active' : ''}`, onclick: () => { channel = key; renderChips(); load(); },
    }, label)));
  }

  async function load() {
    setChildren(holder, loader());
    try {
      const items = await api.get('/admin/notifications', { channel });
      if (!channel) {
        const by = (c) => items.filter((n) => n.channel === c).length;
        setChildren(statsRow,
          statTile('Total notifications', items.length, 'send', 'teal'),
          statTile('Email', by('email'), 'mail', 'blue'),
          statTile('SMS', by('sms'), 'sms', 'violet'),
          statTile('In-app', by('in_app'), 'bell', 'amber'));
      }
      setChildren(holder, table([
        { title: 'Time', render: (n) => h('span', { class: 'nowrap' }, fmtDateTime(n.created_at)) },
        { title: 'Recipient', class: 'col-person', render: (n) => n.user_name || `#${n.user_id}` },
        { title: 'Channel', render: (n) => channelBadge(n.channel) },
        { title: 'Event', render: (n) => EVENT_LABELS[n.event] || n.event || '—' },
        { title: 'Message', class: 'col-wide', render: (n) => h('div', {}, h('b', {}, n.subject || ''), h('div', { class: 'muted small clamp-2' }, n.body)) },
        { title: 'Status', render: (n) => h('span', { class: `chip ${n.status === 'sent' ? 'chip-ok' : 'chip-failed'}` }, n.status === 'sent' ? 'Sent' : 'Failed') },
      ], items, { empty: 'No notifications yet', emptyIcon: 'bell', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  const runBtn = h('button', { type: 'button', class: 'btn btn-primary' }, icon('send', 16), 'Send reminders');
  runBtn.addEventListener('click', async () => {
    runBtn.disabled = true;
    try {
      const { sent } = await api.post('/admin/reminders/run');
      toast(sent ? `Reminders sent: ${sent}` : 'No appointments need a reminder', sent ? 'success' : 'info');
      load();
    } catch (e) {
      toast(e.message, 'error');
    } finally {
      runBtn.disabled = false;
    }
  });

  renderChips();
  load();

  return h('div', { class: 'stack-lg' },
    pageHeader('Notifications', 'Email, SMS and in-app messages sent by the system', runBtn),
    h('div', { class: 'notice subtle' }, icon('info', 18), h('span', {}, 'Reminders are sent automatically on a schedule. This button runs the check manually: patients with appointments in the coming hours will receive a reminder through their chosen channel.')),
    statsRow,
    h('section', { class: 'card' }, h('div', { class: 'filters' }, channelChips), holder));
}
