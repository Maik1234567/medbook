// Каталог лікарів: фільтр за спеціалізацією та пошук.
import { api } from '../api.js';
import { h, icon, loader, emptyState, errorBox, pageHeader, debounce, setChildren } from '../ui.js';
import { doctorCard } from '../components.js';

export default async function doctors({ query, navigate }) {
  const specs = await api.get('/specializations');
  const state = { specialization_id: query.specialization_id || '', q: query.q || '' };

  const results = h('div', { class: 'doctor-grid' });
  const counter = h('span', { class: 'muted' });
  const chips = h('div', { class: 'filter-chips' });

  function renderChips() {
    const all = [['', 'Усі', specs.reduce((sum, s) => sum + (s.doctors_count || 0), 0)], ...specs.map((s) => [String(s.id), s.name, s.doctors_count])];
    setChildren(chips, ...all.map(([id, name, count]) => h('button', {
      type: 'button',
      class: `filter-chip ${state.specialization_id === id ? 'active' : ''}`,
      onclick: () => { state.specialization_id = id; renderChips(); syncUrl(); load(); },
    }, name, h('span', { class: 'count' }, count))));
  }

  const searchInput = h('input', {
    type: 'search', class: 'input', placeholder: "Пошук за прізвищем або ім'ям лікаря", value: state.q, 'aria-label': 'Пошук',
    oninput: debounce(() => { state.q = searchInput.value.trim(); syncUrl(); load(); }, 300),
  });

  function syncUrl() {
    const params = new URLSearchParams();
    if (state.specialization_id) params.set('specialization_id', state.specialization_id);
    if (state.q) params.set('q', state.q);
    const qs = params.toString();
    history.replaceState(null, '', `#/doctors${qs ? `?${qs}` : ''}`);
  }

  let seq = 0;
  async function load() {
    const current = ++seq;
    setChildren(results, loader());
    try {
      const list = await api.get('/doctors', { specialization_id: state.specialization_id, q: state.q });
      if (current !== seq) return;
      counter.textContent = `Знайдено лікарів: ${list.length}`;
      setChildren(results, ...(list.length
        ? list.map((d) => doctorCard(d, navigate))
        : [emptyState('Лікарів не знайдено. Спробуйте змінити фільтри або пошуковий запит.', 'search')]));
    } catch (e) {
      setChildren(results, errorBox(e));
    }
  }

  renderChips();
  load();

  return h('div', { class: 'container page' },
    pageHeader('Наші лікарі', 'Оберіть спеціаліста та запишіться на зручний для вас час'),
    h('div', { class: 'card toolbar' },
      h('div', { class: 'search-box' }, icon('search', 18), searchInput),
      chips),
    h('div', { class: 'results-head' }, counter),
    results);
}
