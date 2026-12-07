// REST-клієнт: єдина точка доступу до бекенду (/api/v1), додає JWT і перетворює помилки на ApiError.
import { auth } from './store.js';

export class ApiError extends Error {
  constructor(status, code, message, details = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export class ApiClient {
  constructor(baseUrl, store) {
    this.baseUrl = baseUrl;
    this.store = store;
    this.onUnauthorized = null;
  }

  buildUrl(path, query) {
    const params = new URLSearchParams();
    if (query) {
      for (const [key, value] of Object.entries(query)) {
        if (value !== undefined && value !== null && value !== '') params.set(key, value);
      }
    }
    const qs = params.toString();
    return `${this.baseUrl}${path}${qs ? `?${qs}` : ''}`;
  }

  headers(hasBody, accept = 'application/json') {
    const headers = { Accept: accept };
    if (hasBody) headers['Content-Type'] = 'application/json';
    if (this.store.token) headers.Authorization = `Bearer ${this.store.token}`;
    return headers;
  }

  async request(method, path, { body, query } = {}) {
    let response;
    try {
      response = await fetch(this.buildUrl(path, query), {
        method,
        headers: this.headers(body !== undefined),
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch {
      throw new ApiError(0, 'network_error', "Немає з'єднання з сервером. Перевірте, чи запущено бекенд.");
    }

    if (response.status === 204) return null;

    let data = null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      try { data = await response.json(); } catch { data = null; }
    }

    if (!response.ok) {
      const error = (data && data.error) || {};
      if (response.status === 401 && this.store.token && !path.startsWith('/auth/login')) {
        this.store.clear();
        if (this.onUnauthorized) this.onUnauthorized();
      }
      throw new ApiError(
        response.status,
        error.code || 'http_error',
        error.message || `Помилка сервера (${response.status})`,
        error.details || {},
      );
    }
    return data;
  }

  get(path, query) { return this.request('GET', path, { query }); }
  post(path, body = {}) { return this.request('POST', path, { body }); }
  put(path, body = {}) { return this.request('PUT', path, { body }); }
  patch(path, body = {}) { return this.request('PATCH', path, { body }); }
  delete(path) { return this.request('DELETE', path); }

  /** Завантажує файл (наприклад, CSV-звіт) з авторизацією і зберігає його. */
  async download(path, query, filename) {
    let response;
    try {
      response = await fetch(this.buildUrl(path, query), { headers: this.headers(false, '*/*') });
    } catch {
      throw new ApiError(0, 'network_error', "Немає з'єднання з сервером.");
    }
    if (!response.ok) throw new ApiError(response.status, 'download_failed', 'Не вдалося завантажити файл');
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}

export const api = new ApiClient('/api/v1', auth);
