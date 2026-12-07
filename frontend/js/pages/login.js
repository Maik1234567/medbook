// Вхід у систему (JWT) + підказка з демо-акаунтами.
import { api } from '../api.js';
import { auth, homeFor } from '../store.js';
import { h, icon, toast, ROLE_LABELS } from '../ui.js';

const DEMO = [
  ['patient', 'patient@medbook.ua', 'patient123'],
  ['doctor', 'o.kovalenko@medbook.ua', 'doctor123'],
  ['admin', 'admin@medbook.ua', 'admin123'],
];

export default async function login({ navigate }) {
  const email = h('input', { class: 'input', type: 'email', name: 'email', required: true, autocomplete: 'username', placeholder: 'you@example.com' });
  const password = h('input', { class: 'input', type: 'password', name: 'password', required: true, autocomplete: 'current-password', placeholder: '••••••••' });
  const error = h('div', { class: 'form-error', role: 'alert' });
  const submit = h('button', { type: 'submit', class: 'btn btn-primary btn-lg btn-block' }, 'Увійти');

  const form = h('form', {
    class: 'stack',
    novalidate: true,
    onsubmit: async (e) => {
      e.preventDefault();
      error.textContent = '';
      if (!email.value.trim() || !password.value) {
        error.textContent = 'Вкажіть email і пароль';
        return;
      }
      submit.disabled = true;
      try {
        const { token, user } = await api.post('/auth/login', { email: email.value.trim(), password: password.value });
        auth.setSession(token, user);
        const parts = user.full_name.trim().split(/\s+/);
        toast(`Вітаємо, ${parts.length === 3 ? parts[1] : user.full_name}!`);
        navigate(auth.takeRedirect() || homeFor(user.role));
      } catch (err) {
        error.textContent = err.message;
      } finally {
        submit.disabled = false;
      }
    },
  },
  h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Email'), email),
  h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Пароль'), password),
  error,
  submit);

  const demo = h('div', { class: 'demo-box' },
    h('div', { class: 'demo-title' }, icon('info', 16), 'Демо-акаунти (натисніть, щоб заповнити)'),
    DEMO.map(([role, mail, pass]) => h('button', {
      type: 'button',
      class: 'demo-row',
      onclick: () => { email.value = mail; password.value = pass; },
    }, h('span', { class: `role-pill role-${role}` }, ROLE_LABELS[role]), h('span', { class: 'mono' }, mail), h('span', { class: 'mono muted' }, pass))));

  return h('div', { class: 'auth-page' },
    h('div', { class: 'auth-card card' },
      h('div', { class: 'auth-head' },
        h('span', { class: 'auth-icon' }, icon('user', 26)),
        h('h1', {}, 'Вхід до кабінету'),
        h('p', { class: 'muted' }, 'Пацієнти, лікарі та адміністратори входять через одну форму')),
      form,
      h('p', { class: 'auth-switch muted' }, 'Ще немає акаунта? ', h('a', { href: '#/register' }, 'Зареєструватися')),
      demo));
}
