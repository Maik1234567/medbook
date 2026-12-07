// Головна сторінка: пошук лікаря, спеціалізації, як працює запис.
import { api } from '../api.js';
import { auth, homeFor } from '../store.js';
import { h, icon, avatar, statusBadge, plural } from '../ui.js';

function heroIllustration() {
  return h('div', { class: 'hero-art', 'aria-hidden': 'true' },
    h('div', { class: 'hero-card main' },
      h('div', { class: 'hc-head' }, h('span', { class: 'hc-icon' }, icon('calendar', 20)), h('div', {}, h('b', {}, 'Ваш наступний прийом'), h('span', { class: 'muted' }, 'Завтра, 10:30'))),
      h('div', { class: 'hc-doctor' }, avatar('Олександр Коваленко', 'md'), h('div', {}, h('b', {}, 'Коваленко О. В.'), h('span', { class: 'muted' }, 'Кардіолог · каб. 204'))),
      h('div', { class: 'hc-foot' }, statusBadge('confirmed'), h('span', { class: 'muted' }, '30 хв'))),
    h('div', { class: 'hero-card bubble' }, h('span', { class: 'hc-icon small' }, icon('bell', 16)), h('div', {}, h('b', {}, 'Нагадування надіслано'), h('span', { class: 'muted' }, 'Email · SMS'))),
    h('div', { class: 'hero-card slots' },
      h('b', {}, 'Вільний час'),
      h('div', { class: 'mini-slots' }, ['09:00', '09:30', '10:00', '11:30', '12:00', '14:30'].map((t, i) => h('span', { class: i === 2 ? 'sel' : i === 1 ? 'off' : '' }, t)))));
}

export default async function home({ navigate }) {
  const [specs, doctors] = await Promise.all([api.get('/specializations'), api.get('/doctors')]);

  const search = h('input', { type: 'search', class: 'input input-lg', placeholder: 'Прізвище лікаря або спеціалізація…', 'aria-label': 'Пошук лікаря' });
  const form = h('form', {
    class: 'hero-search',
    onsubmit: (e) => {
      e.preventDefault();
      const q = search.value.trim();
      navigate(q ? `/doctors?q=${encodeURIComponent(q)}` : '/doctors');
    },
  }, icon('search', 20), search, h('button', { type: 'submit', class: 'btn btn-primary btn-lg' }, 'Знайти лікаря'));

  const ctaHref = auth.isAuthenticated ? homeFor(auth.role) : '/register';
  const ctaLabel = auth.isAuthenticated ? 'Мій кабінет' : 'Створити акаунт';

  const hero = h('section', { class: 'hero' },
    h('div', { class: 'container hero-inner' },
      h('div', { class: 'hero-text' },
        h('span', { class: 'eyebrow' }, icon('heart', 15), 'Онлайн-реєстратура клініки'),
        h('h1', {}, 'Запис до лікаря — ', h('span', { class: 'accent' }, 'без черг і дзвінків')),
        h('p', { class: 'lead' }, 'Оберіть спеціаліста, зручну дату й вільний час. Ми нагадаємо про візит електронною поштою або SMS, а історія прийомів завжди буде у вашому кабінеті.'),
        form,
        h('div', { class: 'hero-cta' },
          h('a', { href: '#/doctors', class: 'btn btn-white' }, icon('stethoscope', 17), 'Усі лікарі'),
          h('a', { href: `#${ctaHref}`, class: 'btn btn-ghost-light' }, ctaLabel, icon('arrowRight', 16))),
        h('div', { class: 'hero-stats' },
          h('div', {}, h('b', {}, doctors.length), h('span', {}, plural(doctors.length, ['лікар', 'лікарі', 'лікарів']))),
          h('div', {}, h('b', {}, specs.length), h('span', {}, plural(specs.length, ['спеціалізація', 'спеціалізації', 'спеціалізацій']))),
          h('div', {}, h('b', {}, '24/7'), h('span', {}, 'онлайн-запис')))),
      heroIllustration()));

  const specGrid = h('div', { class: 'spec-grid' }, specs.map((s) => h('a', { href: `#/doctors?specialization_id=${s.id}`, class: 'spec-card card card-hover' },
    h('span', { class: 'spec-icon' }, icon('stethoscope', 22)),
    h('div', {},
      h('h3', {}, s.name),
      s.description ? h('p', { class: 'muted clamp-2' }, s.description) : null,
      h('span', { class: 'spec-count' }, `${s.doctors_count} ${plural(s.doctors_count, ['лікар', 'лікарі', 'лікарів'])}`, icon('arrowRight', 14))))));

  const steps = [
    ['search', 'Оберіть лікаря', 'Фільтруйте за спеціалізацією або знайдіть лікаря за прізвищем.'],
    ['calendar', 'Виберіть час', 'Бачите лише вільні слоти з урахуванням графіка лікаря.'],
    ['check', 'Підтвердіть запис', 'Вкажіть причину звернення — лікар підготується заздалегідь.'],
    ['bell', 'Отримайте нагадування', 'Email або SMS напередодні прийому, усе — у кабінеті.'],
  ];

  return h('div', { class: 'home' },
    hero,
    h('section', { class: 'container section' },
      h('div', { class: 'section-head' },
        h('div', {}, h('h2', {}, 'Спеціалізації'), h('p', { class: 'muted' }, 'Оберіть напрям, щоб побачити лікарів і вільний час')),
        h('a', { href: '#/doctors', class: 'btn btn-outline' }, 'Усі лікарі', icon('arrowRight', 16))),
      specGrid),
    h('section', { class: 'container section' },
      h('div', { class: 'section-head' }, h('div', {}, h('h2', {}, 'Як працює запис'), h('p', { class: 'muted' }, 'Чотири кроки — і ви записані на прийом'))),
      h('div', { class: 'steps' }, steps.map(([ic, t, d], i) => h('div', { class: 'step card' },
        h('div', { class: 'step-num' }, i + 1),
        h('span', { class: 'step-icon' }, icon(ic, 22)),
        h('h3', {}, t),
        h('p', { class: 'muted' }, d))))));
}
