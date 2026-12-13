import { api } from '../api.js';
import { auth } from '../store.js';
import { h, icon, toast, readForm, toISODate } from '../ui.js';

const PHONE_RE = /^\+?[0-9\s\-()]{10,18}$/;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default async function register({ navigate }) {
  const error = h('div', { class: 'form-error', role: 'alert' });
  const submit = h('button', { type: 'submit', class: 'btn btn-primary btn-lg btn-block' }, 'Create account');
  const today = toISODate(new Date());

  const form = h('form', { class: 'stack', novalidate: true },
    h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Full name'), h('input', { class: 'input', name: 'full_name', required: true, placeholder: 'Olena Petrenko', autocomplete: 'name' })),
    h('div', { class: 'form-grid' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Email'), h('input', { class: 'input', type: 'email', name: 'email', required: true, placeholder: 'you@example.com', autocomplete: 'email' })),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Phone'), h('input', { class: 'input', type: 'tel', name: 'phone', required: true, placeholder: '+380 67 123 45 67', autocomplete: 'tel' }))),
    h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Date of birth'), h('input', { class: 'input', type: 'date', name: 'birth_date', required: true, max: today })),
    h('div', { class: 'form-grid' },
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Password'), h('input', { class: 'input', type: 'password', name: 'password', required: true, minlength: 6, autocomplete: 'new-password', placeholder: 'At least 6 characters' })),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, 'Repeat password'), h('input', { class: 'input', type: 'password', name: 'password2', required: true, autocomplete: 'new-password' }))),
    error,
    submit);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    error.textContent = '';
    const data = readForm(form);
    const problems = [];
    if (!data.full_name || data.full_name.split(/\s+/).length < 2) problems.push('enter your first and last name');
    if (!data.email || !EMAIL_RE.test(data.email)) problems.push('invalid email');
    if (!data.phone || !PHONE_RE.test(data.phone)) problems.push('invalid phone number');
    if (!data.birth_date) problems.push('enter your date of birth');
    if (!data.password || data.password.length < 6) problems.push('the password must be at least 6 characters long');
    if (data.password !== data.password2) problems.push('the passwords do not match');
    if (problems.length) {
      error.textContent = `Please check the form: ${problems.join('; ')}.`;
      return;
    }
    submit.disabled = true;
    try {
      const { token, user } = await api.post('/auth/register', {
        full_name: data.full_name, email: data.email, phone: data.phone, birth_date: data.birth_date, password: data.password,
      });
      auth.setSession(token, user);
      toast('Account created. Welcome to MedBook!');
      navigate(auth.takeRedirect() || '/doctors');
    } catch (err) {
      error.textContent = err.message;
    } finally {
      submit.disabled = false;
    }
  });

  return h('div', { class: 'auth-page' },
    h('div', { class: 'auth-card card wide' },
      h('div', { class: 'auth-head' },
        h('span', { class: 'auth-icon' }, icon('heart', 26)),
        h('h1', {}, 'Patient registration'),
        h('p', { class: 'muted' }, 'After signing up you can book doctors online')),
      form,
      h('p', { class: 'auth-switch muted' }, 'Already have an account? ', h('a', { href: '#/login' }, 'Sign in'))));
}
