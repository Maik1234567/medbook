// Адмін: журнал надісланих сповіщень і ручний запуск нагадувань.
import { api } from '../api.js';
import { h, icon, pageHeader, table, toast, channelBadge, fmtDateTime, loader, errorBox, EVENT_LABELS, CHANNEL_LABELS, statTile, setChildren } from '../ui.js';

export default async function adminNotifications() {
  let channel = '';
  const holder = h('div', {});
  const statsRow = h('div', { class: 'stats-row' });

  const channelChips = h('div', { class: 'filter-chips' });
  function renderChips() {
    setChildren(channelChips, ...[['', 'Усі канали'], ...Object.entries(CHANNEL_LABELS)].map(([key, label]) => h('button', {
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
          statTile('Усього сповіщень', items.length, 'send', 'teal'),
          statTile('Email', by('email'), 'mail', 'blue'),
          statTile('SMS', by('sms'), 'sms', 'violet'),
          statTile('У кабінеті', by('in_app'), 'bell', 'amber'));
      }
      setChildren(holder, table([
        { title: 'Час', render: (n) => h('span', { class: 'nowrap' }, fmtDateTime(n.created_at)) },
        { title: 'Отримувач', class: 'col-person', render: (n) => n.user_name || `#${n.user_id}` },
        { title: 'Канал', render: (n) => channelBadge(n.channel) },
        { title: 'Подія', render: (n) => EVENT_LABELS[n.event] || n.event || '—' },
        { title: 'Повідомлення', class: 'col-wide', render: (n) => h('div', {}, h('b', {}, n.subject || ''), h('div', { class: 'muted small clamp-2' }, n.body)) },
        { title: 'Статус', render: (n) => h('span', { class: `chip ${n.status === 'sent' ? 'chip-ok' : 'chip-failed'}` }, n.status === 'sent' ? 'Надіслано' : 'Помилка') },
      ], items, { empty: 'Сповіщень ще немає', emptyIcon: 'bell', pageSize: 25 }));
    } catch (e) {
      setChildren(holder, errorBox(e));
    }
  }

  const runBtn = h('button', { type: 'button', class: 'btn btn-primary' }, icon('send', 16), 'Надіслати нагадування');
  runBtn.addEventListener('click', async () => {
    runBtn.disabled = true;
    try {
      const { sent } = await api.post('/admin/reminders/run');
      toast(sent ? `Надіслано нагадувань: ${sent}` : 'Немає прийомів, що потребують нагадування', sent ? 'success' : 'info');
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
    pageHeader('Сповіщення', 'Email, SMS та повідомлення в кабінеті, надіслані системою', runBtn),
    h('div', { class: 'notice subtle' }, icon('info', 18), h('span', {}, 'Нагадування надсилаються автоматично за розкладом. Кнопка запускає перевірку вручну: пацієнти з прийомами в найближчі години отримають нагадування обраним каналом.')),
    statsRow,
    h('section', { class: 'card' }, h('div', { class: 'filters' }, channelChips), holder));
}
