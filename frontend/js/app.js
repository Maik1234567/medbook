// Точка входу SPA: маршрутизатор на hash-адресах, шапка/футер, перевірка ролей, адмін-оболонка.
import { auth, homeFor } from './store.js';
import { api } from './api.js';
import { h, icon, toast, loader, emptyState, ROLE_LABELS, avatar, button, setChildren } from './ui.js';

const routes = [
  { path: '/', load: () => import('./pages/home.js'), title: 'Головна' },
  { path: '/doctors', load: () => import('./pages/doctors.js'), title: 'Лікарі' },
  { path: '/doctors/:id', load: () => import('./pages/doctor-detail.js'), title: 'Лікар' },
  { path: '/login', load: () => import('./pages/login.js'), title: 'Вхід', guestOnly: true },
  { path: '/register', load: () => import('./pages/register.js'), title: 'Реєстрація', guestOnly: true },

  { path: '/my/appointments', load: () => import('./pages/my-appointments.js'), title: 'Мої записи', roles: ['patient'] },
  { path: '/my/notifications', load: () => import('./pages/notifications.js'), title: 'Сповіщення', roles: ['patient', 'doctor', 'admin'] },
  { path: '/my/profile', load: () => import('./pages/profile.js'), title: 'Профіль', roles: ['patient', 'doctor', 'admin'] },

  { path: '/doctor/schedule', load: () => import('./pages/doctor-schedule.js'), title: 'Мій розклад', roles: ['doctor'] },
  { path: '/doctor/history', load: () => import('./pages/doctor-history.js'), title: 'Історія прийомів', roles: ['doctor'] },

  { path: '/admin', load: () => import('./pages/admin-dashboard.js'), title: 'Дашборд', roles: ['admin'], admin: true },
  { path: '/admin/appointments', load: () => import('./pages/admin-appointments.js'), title: 'Записи', roles: ['admin'], admin: true },
  { path: '/admin/doctors', load: () => import('./pages/admin-doctors.js'), title: 'Лікарі', roles: ['admin'], admin: true },
  { path: '/admin/specializations', load: () => import('./pages/admin-specializations.js'), title: 'Спеціалізації', roles: ['admin'], admin: true },
  { path: '/admin/patients', load: () => import('./pages/admin-patients.js'), title: 'Пацієнти', roles: ['admin'], admin: true },
  { path: '/admin/notifications', load: () => import('./pages/admin-notifications.js'), title: 'Сповіщення', roles: ['admin'], admin: true },
  { path: '/admin/reports', load: () => import('./pages/admin-reports.js'), title: 'Звіти', roles: ['admin'], admin: true },
  { path: '/admin/audit', load: () => import('./pages/admin-audit.js'), title: 'Журнал подій', roles: ['admin'], admin: true },
  { path: '/admin/settings', load: () => import('./pages/admin-settings.js'), title: 'Налаштування', roles: ['admin'], admin: true },
];

const NAV = {
  guest: [['/', 'Головна', 'home'], ['/doctors', 'Лікарі', 'stethoscope']],
  patient: [['/doctors', 'Лікарі', 'stethoscope'], ['/my/appointments', 'Мої записи', 'calendar'], ['/my/notifications', 'Сповіщення', 'bell'], ['/my/profile', 'Профіль', 'user']],
  doctor: [['/doctor/schedule', 'Мій розклад', 'calendar'], ['/doctor/history', 'Історія прийомів', 'list'], ['/my/notifications', 'Сповіщення', 'bell'], ['/my/profile', 'Профіль', 'user']],
  admin: [['/admin', 'Адмін-панель', 'shield'], ['/doctors', 'Каталог лікарів', 'stethoscope'], ['/my/profile', 'Профіль', 'user']],
};

const ADMIN_MENU = [
  ['/admin', 'Дашборд', 'grid'],
  ['/admin/appointments', 'Записи на прийом', 'calendar'],
  ['/admin/doctors', 'Лікарі', 'stethoscope'],
  ['/admin/specializations', 'Спеціалізації', 'tag'],
  ['/admin/patients', 'Пацієнти', 'users'],
  ['/admin/notifications', 'Сповіщення', 'bell'],
  ['/admin/reports', 'Звіти', 'chart'],
  ['/admin/audit', 'Журнал подій', 'activity'],
  ['/admin/settings', 'Налаштування', 'settings'],
];

/* ----------------------------- Routing ----------------------------- */

function parseHash() {
  const raw = location.hash.replace(/^#/, '') || '/';
  const [path, qs] = raw.split('?');
  return { path: path || '/', query: Object.fromEntries(new URLSearchParams(qs || '')) };
}

const compiled = routes.map((route) => {
  const keys = [];
  const pattern = route.path.replace(/:[^/]+/g, (m) => { keys.push(m.slice(1)); return '([^/]+)'; });
  return { route, keys, re: new RegExp(`^${pattern}/?$`) };
});

function match(path) {
  for (const { route, keys, re } of compiled) {
    const m = path.match(re);
    if (m) return { route, params: Object.fromEntries(keys.map((k, i) => [k, decodeURIComponent(m[i + 1])])) };
  }
  return null;
}

export function navigate(path, replace = false) {
  const target = `#${path}`;
  if (location.hash === target) {
    render();
    return;
  }
  if (replace) location.replace(target);
  else location.hash = path;
}

function isActive(current, link) {
  if (link === '/') return current === '/';
  if (link === '/admin') return current.startsWith('/admin');
  return current === link || current.startsWith(`${link}/`);
}

/* ----------------------------- Layout ----------------------------- */

function brand() {
  return h('a', { href: '#/', class: 'brand' },
    h('span', { class: 'brand-mark' }, icon('cross', 18)),
    h('span', { class: 'brand-name' }, 'Med', h('b', {}, 'Book')));
}

function renderHeader(currentPath) {
  const header = document.getElementById('app-header');
  const role = auth.role;
  const links = NAV[role] || NAV.guest;
  const nav = h('nav', { class: 'main-nav', 'aria-label': 'Головне меню' },
    links.map(([href, label, ic]) => h('a', { href: `#${href}`, class: `nav-link ${isActive(currentPath, href) ? 'active' : ''}` }, icon(ic, 17), label)));

  const right = auth.isAuthenticated
    ? h('div', { class: 'user-menu' },
      avatar(auth.user.full_name, 'sm'),
      h('div', { class: 'user-meta' }, h('span', { class: 'user-name' }, auth.user.full_name), h('span', { class: 'user-role' }, ROLE_LABELS[role])),
      h('button', { type: 'button', class: 'icon-btn', title: 'Вийти', 'aria-label': 'Вийти', onclick: logout }, icon('logout', 18)))
    : h('div', { class: 'auth-buttons' },
      h('a', { href: '#/login', class: 'btn btn-ghost' }, 'Увійти'),
      h('a', { href: '#/register', class: 'btn btn-primary' }, 'Реєстрація'));

  setChildren(header, h('div', { class: 'container header-inner' }, brand(), nav, right));
}

let clinicInfo = null;
async function renderFooter() {
  const footer = document.getElementById('app-footer');
  try {
    clinicInfo = clinicInfo || await api.get('/clinic');
  } catch {
    clinicInfo = { clinic_name: 'MedBook' };
  }
  setChildren(footer, h('div', { class: 'container footer-inner' },
    h('div', { class: 'footer-brand' }, brand(), h('p', { class: 'muted' }, 'Онлайн-запис до лікаря без черг і дзвінків.')),
    h('div', { class: 'footer-contacts' },
      h('b', {}, clinicInfo.clinic_name || 'MedBook'),
      clinicInfo.clinic_address ? h('span', {}, icon('home', 15), clinicInfo.clinic_address) : null,
      clinicInfo.clinic_phone ? h('span', {}, icon('phone', 15), clinicInfo.clinic_phone) : null),
    h('div', { class: 'footer-copy muted' }, `© ${new Date().getFullYear()} MedBook · Курсова робота з дисципліни «Документування ПЗ та шаблони проєктування»`)));
}

function adminShell(currentPath, content) {
  const sidebar = h('aside', { class: 'admin-sidebar' },
    h('div', { class: 'sidebar-title' }, icon('shield', 16), 'Адміністрування'),
    h('nav', {}, ADMIN_MENU.map(([href, label, ic]) => h('a', {
      href: `#${href}`,
      class: `side-link ${(href === '/admin' ? currentPath === '/admin' : currentPath.startsWith(href)) ? 'active' : ''}`,
    }, icon(ic, 18), label))));
  return h('div', { class: 'admin-layout container' }, sidebar, h('section', { class: 'admin-content' }, content));
}

function logout() {
  auth.clear();
  toast('Ви вийшли з системи', 'info');
  navigate('/');
}

function notFound() {
  return h('div', { class: 'container page' }, emptyState('Сторінку не знайдено', 'search', button('На головну', { onclick: () => navigate('/') }, 'home')));
}

function forbidden() {
  return h('div', { class: 'container page' }, emptyState('У вас немає доступу до цієї сторінки', 'shield', button('На мою сторінку', { onclick: () => navigate(homeFor(auth.role)) }, 'home')));
}

function failure(error) {
  return h('div', { class: 'container page' }, emptyState(error?.message || 'Не вдалося завантажити сторінку', 'alert', button('Спробувати ще раз', { onclick: () => render() }, 'refresh')));
}

/* ----------------------------- Render loop ----------------------------- */

let renderSeq = 0;

async function render() {
  const seq = ++renderSeq;
  document.getElementById('modal-root').replaceChildren();
  const { path, query } = parseHash();
  const view = document.getElementById('view');
  renderHeader(path);
  const found = match(path);
  if (!found) {
    setChildren(view, notFound());
    return;
  }
  const { route, params } = found;
  const role = auth.role;

  if (route.guestOnly && auth.isAuthenticated) {
    navigate(homeFor(role), true);
    return;
  }
  if (route.roles && !route.roles.includes(role)) {
    if (!auth.isAuthenticated) {
      auth.setRedirect(path);
      toast('Увійдіть, щоб продовжити', 'info');
      navigate('/login', true);
      return;
    }
    setChildren(view, forbidden());
    return;
  }

  setChildren(view, route.admin ? adminShell(path, loader()) : h('div', { class: 'container page' }, loader()));
  try {
    const module = await route.load();
    const node = await module.default({ params, query, navigate, path });
    if (seq !== renderSeq) return;
    setChildren(view, route.admin ? adminShell(path, node) : node);
    document.title = `${route.title} · MedBook`;
    window.scrollTo({ top: 0 });
  } catch (error) {
    if (seq !== renderSeq) return;
    console.error(error);
    setChildren(view, route.admin ? adminShell(path, failure(error)) : failure(error));
  }
}

api.onUnauthorized = () => {
  toast('Сесія завершилась. Увійдіть знову.', 'info');
  navigate('/login', true);
};

auth.subscribe(() => renderHeader(parseHash().path));
window.addEventListener('hashchange', render);
window.addEventListener('DOMContentLoaded', () => {
  if (!location.hash) location.replace('#/');
  render();
  renderFooter();
});
