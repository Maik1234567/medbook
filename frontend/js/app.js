import { auth, homeFor } from './store.js';
import { api } from './api.js';
import { h, icon, toast, loader, emptyState, ROLE_LABELS, avatar, button, setChildren } from './ui.js';

const routes = [
  { path: '/', load: () => import('./pages/home.js'), title: 'Home' },
  { path: '/doctors', load: () => import('./pages/doctors.js'), title: 'Doctors' },
  { path: '/doctors/:id', load: () => import('./pages/doctor-detail.js'), title: 'Doctor' },
  { path: '/login', load: () => import('./pages/login.js'), title: 'Sign in', guestOnly: true },
  { path: '/register', load: () => import('./pages/register.js'), title: 'Sign up', guestOnly: true },

  { path: '/my/appointments', load: () => import('./pages/my-appointments.js'), title: 'My appointments', roles: ['patient'] },
  { path: '/my/notifications', load: () => import('./pages/notifications.js'), title: 'Notifications', roles: ['patient', 'doctor', 'admin'] },
  { path: '/my/profile', load: () => import('./pages/profile.js'), title: 'Profile', roles: ['patient', 'doctor', 'admin'] },

  { path: '/doctor/schedule', load: () => import('./pages/doctor-schedule.js'), title: 'My schedule', roles: ['doctor'] },
  { path: '/doctor/history', load: () => import('./pages/doctor-history.js'), title: 'Appointment history', roles: ['doctor'] },

  { path: '/admin', load: () => import('./pages/admin-dashboard.js'), title: 'Dashboard', roles: ['admin'], admin: true },
  { path: '/admin/appointments', load: () => import('./pages/admin-appointments.js'), title: 'Appointments', roles: ['admin'], admin: true },
  { path: '/admin/doctors', load: () => import('./pages/admin-doctors.js'), title: 'Doctors', roles: ['admin'], admin: true },
  { path: '/admin/specializations', load: () => import('./pages/admin-specializations.js'), title: 'Specializations', roles: ['admin'], admin: true },
  { path: '/admin/patients', load: () => import('./pages/admin-patients.js'), title: 'Patients', roles: ['admin'], admin: true },
  { path: '/admin/notifications', load: () => import('./pages/admin-notifications.js'), title: 'Notifications', roles: ['admin'], admin: true },
  { path: '/admin/reports', load: () => import('./pages/admin-reports.js'), title: 'Reports', roles: ['admin'], admin: true },
  { path: '/admin/audit', load: () => import('./pages/admin-audit.js'), title: 'Event log', roles: ['admin'], admin: true },
  { path: '/admin/settings', load: () => import('./pages/admin-settings.js'), title: 'Settings', roles: ['admin'], admin: true },
];

const NAV = {
  guest: [['/', 'Home', 'home'], ['/doctors', 'Doctors', 'stethoscope']],
  patient: [['/doctors', 'Doctors', 'stethoscope'], ['/my/appointments', 'My appointments', 'calendar'], ['/my/notifications', 'Notifications', 'bell'], ['/my/profile', 'Profile', 'user']],
  doctor: [['/doctor/schedule', 'My schedule', 'calendar'], ['/doctor/history', 'Appointment history', 'list'], ['/my/notifications', 'Notifications', 'bell'], ['/my/profile', 'Profile', 'user']],
  admin: [['/admin', 'Admin panel', 'shield'], ['/doctors', 'Doctor catalog', 'stethoscope'], ['/my/profile', 'Profile', 'user']],
};

const ADMIN_MENU = [
  ['/admin', 'Dashboard', 'grid'],
  ['/admin/appointments', 'Appointments', 'calendar'],
  ['/admin/doctors', 'Doctors', 'stethoscope'],
  ['/admin/specializations', 'Specializations', 'tag'],
  ['/admin/patients', 'Patients', 'users'],
  ['/admin/notifications', 'Notifications', 'bell'],
  ['/admin/reports', 'Reports', 'chart'],
  ['/admin/audit', 'Event log', 'activity'],
  ['/admin/settings', 'Settings', 'settings'],
];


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


function brand() {
  return h('a', { href: '#/', class: 'brand' },
    h('span', { class: 'brand-mark' }, icon('cross', 18)),
    h('span', { class: 'brand-name' }, 'Med', h('b', {}, 'Book')));
}

function renderHeader(currentPath) {
  const header = document.getElementById('app-header');
  const role = auth.role;
  const links = NAV[role] || NAV.guest;
  const nav = h('nav', { class: 'main-nav', 'aria-label': 'Main menu' },
    links.map(([href, label, ic]) => h('a', { href: `#${href}`, class: `nav-link ${isActive(currentPath, href) ? 'active' : ''}` }, icon(ic, 17), label)));

  const right = auth.isAuthenticated
    ? h('div', { class: 'user-menu' },
      avatar(auth.user.full_name, 'sm'),
      h('div', { class: 'user-meta' }, h('span', { class: 'user-name' }, auth.user.full_name), h('span', { class: 'user-role' }, ROLE_LABELS[role])),
      h('button', { type: 'button', class: 'icon-btn', title: 'Sign out', 'aria-label': 'Sign out', onclick: logout }, icon('logout', 18)))
    : h('div', { class: 'auth-buttons' },
      h('a', { href: '#/login', class: 'btn btn-ghost' }, 'Sign in'),
      h('a', { href: '#/register', class: 'btn btn-primary' }, 'Sign up'));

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
    h('div', { class: 'footer-brand' }, brand(), h('p', { class: 'muted' }, 'Book a doctor online, with no queues or phone calls.')),
    h('div', { class: 'footer-contacts' },
      h('b', {}, clinicInfo.clinic_name || 'MedBook'),
      clinicInfo.clinic_address ? h('span', {}, icon('home', 15), clinicInfo.clinic_address) : null,
      clinicInfo.clinic_phone ? h('span', {}, icon('phone', 15), clinicInfo.clinic_phone) : null),
    h('div', { class: 'footer-copy muted' }, `© ${new Date().getFullYear()} MedBook · Course project for "Software Documentation and Design Patterns"`)));
}

function adminShell(currentPath, content) {
  const sidebar = h('aside', { class: 'admin-sidebar' },
    h('div', { class: 'sidebar-title' }, icon('shield', 16), 'Administration'),
    h('nav', {}, ADMIN_MENU.map(([href, label, ic]) => h('a', {
      href: `#${href}`,
      class: `side-link ${(href === '/admin' ? currentPath === '/admin' : currentPath.startsWith(href)) ? 'active' : ''}`,
    }, icon(ic, 18), label))));
  return h('div', { class: 'admin-layout container' }, sidebar, h('section', { class: 'admin-content' }, content));
}

function logout() {
  auth.clear();
  toast('You have signed out', 'info');
  navigate('/');
}

function notFound() {
  return h('div', { class: 'container page' }, emptyState('Page not found', 'search', button('Go to home page', { onclick: () => navigate('/') }, 'home')));
}

function forbidden() {
  return h('div', { class: 'container page' }, emptyState('You do not have access to this page', 'shield', button('Go to my page', { onclick: () => navigate(homeFor(auth.role)) }, 'home')));
}

function failure(error) {
  return h('div', { class: 'container page' }, emptyState(error?.message || 'Could not load the page', 'alert', button('Try again', { onclick: () => render() }, 'refresh')));
}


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
      toast('Sign in to continue', 'info');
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
  toast('Your session has expired. Please sign in again.', 'info');
  navigate('/login', true);
};

auth.subscribe(() => renderHeader(parseHash().path));
window.addEventListener('hashchange', render);
window.addEventListener('DOMContentLoaded', () => {
  if (!location.hash) location.replace('#/');
  render();
  renderFooter();
});
