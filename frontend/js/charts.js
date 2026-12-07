// Мінімальна бібліотека SVG-графіків (стовпчикові та лінійні) без зовнішніх залежностей.
const NS = 'http://www.w3.org/2000/svg';
export const PALETTE = ['#0d9488', '#2563eb', '#f59e0b', '#e11d48', '#7c3aed', '#64748b', '#16a34a', '#0891b2'];

function s(tag, attrs = {}, ...children) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) el.setAttribute(k, v);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined) continue;
    el.appendChild(typeof child === 'string' || typeof child === 'number' ? document.createTextNode(String(child)) : child);
  }
  return el;
}

function title(text) {
  return s('title', {}, text);
}

/** «Гарна» шкала осі Y: максимум і крок, кратні 1/2/5·10^n. */
export function niceScale(maxValue, tickCount = 5) {
  if (!Number.isFinite(maxValue) || maxValue <= 0) return { max: tickCount, step: 1 };
  const rough = maxValue / tickCount;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const residual = rough / magnitude;
  const niceStep = (residual > 5 ? 10 : residual > 2 ? 5 : residual > 1 ? 2 : 1) * magnitude;
  const step = Math.max(niceStep, maxValue < tickCount ? 1 : niceStep);
  return { max: Math.ceil(maxValue / step) * step, step };
}

function fmtNumber(v) {
  if (!Number.isFinite(v)) return '—';
  return Number.isInteger(v) ? String(v) : v.toFixed(1);
}

function legend(series, x, y) {
  const g = s('g', { class: 'chart-legend' });
  let offset = 0;
  series.forEach((ser, i) => {
    const color = ser.color || PALETTE[i % PALETTE.length];
    g.appendChild(s('rect', { x: x + offset, y: y - 9, width: 12, height: 12, rx: 3, fill: color }));
    g.appendChild(s('text', { x: x + offset + 18, y: y + 1, class: 'chart-legend-text' }, ser.name));
    offset += 34 + ser.name.length * 7.2;
  });
  return g;
}

function emptyChart() {
  const div = document.createElement('div');
  div.className = 'chart-empty';
  div.textContent = 'Немає даних за обраний період';
  return div;
}

function wrapSvg(svg, extraClass = '') {
  const wrap = document.createElement('div');
  wrap.className = `chart ${extraClass}`.trim();
  wrap.appendChild(svg);
  return wrap;
}

function xLabelEvery(n, maxLabels) {
  return Math.max(1, Math.ceil(n / maxLabels));
}

/** Вертикальна стовпчикова діаграма (кілька серій — згруповані стовпчики). */
export function barChart({ labels = [], series = [], width = 900, height = 320, unit = '', stacked = false }) {
  if (!labels.length || !series.length) return emptyChart();
  const longLabels = labels.some((l) => String(l).length > 10);
  if (longLabels && labels.length <= 14) return horizontalBarChart({ labels, series, width, unit, stacked });
  if (stacked && series.length > 1) return stackedBarChart({ labels, series, width, height, unit });

  const m = { top: 40, right: 16, bottom: labels.length > 10 ? 64 : 40, left: 48 };
  const pw = width - m.left - m.right;
  const ph = height - m.top - m.bottom;
  const maxVal = Math.max(...series.flatMap((ser) => ser.data.map(Number)), 0);
  const { max, step } = niceScale(maxVal);
  const y = (v) => m.top + ph - (v / max) * ph;
  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', class: 'chart-svg' });

  for (let v = 0; v <= max + 1e-9; v += step) {
    svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: y(v), y2: y(v), class: 'chart-grid' }));
    svg.appendChild(s('text', { x: m.left - 8, y: y(v) + 4, class: 'chart-axis', 'text-anchor': 'end' }, fmtNumber(v)));
  }

  const groupW = pw / labels.length;
  const innerW = Math.min(groupW * 0.72, 26 * series.length + 8);
  const barW = innerW / series.length;
  const every = xLabelEvery(labels.length, 16);
  const rotate = labels.length > 10;

  labels.forEach((label, i) => {
    const gx = m.left + groupW * i + (groupW - innerW) / 2;
    series.forEach((ser, si) => {
      const v = Number(ser.data[i]) || 0;
      const color = ser.color || PALETTE[si % PALETTE.length];
      const bh = Math.max((v / max) * ph, v > 0 ? 2 : 0);
      svg.appendChild(s('rect', {
        x: gx + si * barW + 1, y: m.top + ph - bh, width: Math.max(barW - 2, 2), height: bh, rx: 3, fill: color, class: 'chart-bar',
      }, title(`${label} · ${ser.name}: ${fmtNumber(v)}${unit}`)));
    });
    if (i % every === 0) {
      const lx = m.left + groupW * i + groupW / 2;
      const ly = m.top + ph + 18;
      svg.appendChild(s('text', {
        x: lx, y: ly, class: 'chart-axis', 'text-anchor': rotate ? 'end' : 'middle',
        transform: rotate ? `rotate(-35 ${lx} ${ly})` : null,
      }, String(label)));
    }
  });
  svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: m.top + ph, y2: m.top + ph, class: 'chart-baseline' }));
  svg.appendChild(legend(series, m.left, 18));
  return wrapSvg(svg);
}

/** Стовпчикова діаграма з накопиченням (серії складаються в один стовпчик). */
export function stackedBarChart({ labels = [], series = [], width = 900, height = 320, unit = '' }) {
  if (!labels.length || !series.length) return emptyChart();
  const m = { top: 40, right: 16, bottom: labels.length > 10 ? 64 : 40, left: 48 };
  const pw = width - m.left - m.right;
  const ph = height - m.top - m.bottom;
  const totals = labels.map((_, i) => series.reduce((sum, ser) => sum + (Number(ser.data[i]) || 0), 0));
  const { max, step } = niceScale(Math.max(...totals, 0));
  const y = (v) => m.top + ph - (v / max) * ph;
  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', class: 'chart-svg' });
  for (let v = 0; v <= max + 1e-9; v += step) {
    svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: y(v), y2: y(v), class: 'chart-grid' }));
    svg.appendChild(s('text', { x: m.left - 8, y: y(v) + 4, class: 'chart-axis', 'text-anchor': 'end' }, fmtNumber(v)));
  }
  const groupW = pw / labels.length;
  const barW = Math.min(groupW * 0.62, 46);
  const every = xLabelEvery(labels.length, 16);
  const rotate = labels.length > 10;
  labels.forEach((label, i) => {
    const bx = m.left + groupW * i + (groupW - barW) / 2;
    let acc = 0;
    series.forEach((ser, si) => {
      const v = Number(ser.data[i]) || 0;
      if (!v) return;
      const color = ser.color || PALETTE[si % PALETTE.length];
      const top = y(acc + v);
      const bh = y(acc) - top;
      svg.appendChild(s('rect', { x: bx, y: top, width: barW, height: Math.max(bh - 1, 1), rx: 2, fill: color, class: 'chart-bar' },
        title(`${label} · ${ser.name}: ${fmtNumber(v)}${unit}`)));
      acc += v;
    });
    if (totals[i] > 0 && labels.length <= 31) {
      svg.appendChild(s('text', { x: bx + barW / 2, y: y(totals[i]) - 5, class: 'chart-value', 'text-anchor': 'middle' }, fmtNumber(totals[i])));
    }
    if (i % every === 0) {
      const lx = m.left + groupW * i + groupW / 2;
      const ly = m.top + ph + 18;
      svg.appendChild(s('text', {
        x: lx, y: ly, class: 'chart-axis', 'text-anchor': rotate ? 'end' : 'middle',
        transform: rotate ? `rotate(-35 ${lx} ${ly})` : null,
      }, String(label)));
    }
  });
  svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: m.top + ph, y2: m.top + ph, class: 'chart-baseline' }));
  svg.appendChild(legend(series, m.left, 18));
  return wrapSvg(svg);
}

/** Горизонтальна стовпчикова діаграма — для довгих підписів (ПІБ лікарів). */
export function horizontalBarChart({ labels = [], series = [], width = 900, unit = '' }) {
  if (!labels.length || !series.length) return emptyChart();
  const rowH = 22 * series.length + 14;
  const m = { top: 40, right: 64, bottom: 28, left: 262 };
  const height = m.top + m.bottom + rowH * labels.length;
  const pw = width - m.left - m.right;
  const maxVal = Math.max(...series.flatMap((ser) => ser.data.map(Number)), 0);
  const { max, step } = unit === '%' && maxVal <= 100 ? { max: 100, step: 20 } : niceScale(maxVal);
  const x = (v) => m.left + (v / max) * pw;
  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', class: 'chart-svg' });

  for (let v = 0; v <= max + 1e-9; v += step) {
    svg.appendChild(s('line', { x1: x(v), x2: x(v), y1: m.top - 6, y2: height - m.bottom, class: 'chart-grid' }));
    svg.appendChild(s('text', { x: x(v), y: height - m.bottom + 18, class: 'chart-axis', 'text-anchor': 'middle' }, fmtNumber(v) + unit));
  }
  labels.forEach((label, i) => {
    const top = m.top + i * rowH + 7;
    const text = String(label);
    svg.appendChild(s('text', { x: m.left - 12, y: top + (rowH - 14) / 2 + 4, class: 'chart-axis chart-axis-strong', 'text-anchor': 'end' },
      text.length > 32 ? `${text.slice(0, 31)}…` : text));
    series.forEach((ser, si) => {
      const v = Number(ser.data[i]) || 0;
      const color = ser.color || PALETTE[si % PALETTE.length];
      const bw = Math.max(x(v) - m.left, v > 0 ? 2 : 0);
      const by = top + si * 22;
      svg.appendChild(s('rect', { x: m.left, y: by, width: bw, height: 18, rx: 4, fill: color, class: 'chart-bar' },
        title(`${text} · ${ser.name}: ${fmtNumber(v)}${unit}`)));
      svg.appendChild(s('text', { x: m.left + bw + 6, y: by + 13, class: 'chart-value' }, fmtNumber(v) + unit));
    });
  });
  svg.appendChild(legend(series, m.left, 18));
  return wrapSvg(svg);
}

/** Лінійний графік з заливкою під першою серією. */
export function lineChart({ labels = [], series = [], width = 900, height = 320, unit = '' }) {
  if (!labels.length || !series.length) return emptyChart();
  const m = { top: 40, right: 20, bottom: labels.length > 10 ? 64 : 40, left: 48 };
  const pw = width - m.left - m.right;
  const ph = height - m.top - m.bottom;
  const maxVal = Math.max(...series.flatMap((ser) => ser.data.map(Number)), 0);
  const { max, step } = niceScale(maxVal);
  const n = labels.length;
  const x = (i) => m.left + (n === 1 ? pw / 2 : (pw * i) / (n - 1));
  const y = (v) => m.top + ph - (v / max) * ph;
  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', class: 'chart-svg' });

  for (let v = 0; v <= max + 1e-9; v += step) {
    svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: y(v), y2: y(v), class: 'chart-grid' }));
    svg.appendChild(s('text', { x: m.left - 8, y: y(v) + 4, class: 'chart-axis', 'text-anchor': 'end' }, fmtNumber(v)));
  }
  const every = xLabelEvery(n, 14);
  const rotate = n > 10;
  labels.forEach((label, i) => {
    if (i % every !== 0 && i !== n - 1) return;
    const lx = x(i);
    const ly = m.top + ph + 18;
    svg.appendChild(s('text', {
      x: lx, y: ly, class: 'chart-axis', 'text-anchor': rotate ? 'end' : 'middle',
      transform: rotate ? `rotate(-35 ${lx} ${ly})` : null,
    }, String(label)));
  });

  series.forEach((ser, si) => {
    const color = ser.color || PALETTE[si % PALETTE.length];
    const pts = ser.data.map((v, i) => [x(i), y(Number(v) || 0)]);
    const d = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
    if (si === 0 && pts.length > 1) {
      const area = `${d} L${pts[pts.length - 1][0].toFixed(1)},${m.top + ph} L${pts[0][0].toFixed(1)},${m.top + ph} Z`;
      svg.appendChild(s('path', { d: area, fill: color, opacity: 0.1 }));
    }
    svg.appendChild(s('path', { d, fill: 'none', stroke: color, 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
    pts.forEach((p, i) => {
      svg.appendChild(s('circle', { cx: p[0], cy: p[1], r: n > 40 ? 2.5 : 4, fill: '#fff', stroke: color, 'stroke-width': 2, class: 'chart-point' },
        title(`${labels[i]} · ${ser.name}: ${fmtNumber(Number(ser.data[i]) || 0)}${unit}`)));
    });
  });
  svg.appendChild(s('line', { x1: m.left, x2: width - m.right, y1: m.top + ph, y2: m.top + ph, class: 'chart-baseline' }));
  svg.appendChild(legend(series, m.left, 18));
  return wrapSvg(svg);
}

/** Малює графік за описом з API: {type: 'bar'|'line', labels, series:[{name, data}]}. */
export function renderChart(chart, options = {}) {
  if (!chart || !chart.labels) return emptyChart();
  const params = { labels: chart.labels, series: chart.series || [], unit: chart.unit || '', stacked: Boolean(chart.stacked), ...options };
  if (chart.type === 'line') return lineChart(params);
  if (chart.type === 'hbar' || chart.horizontal) return horizontalBarChart(params);
  return barChart(params);
}
