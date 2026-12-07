// Стан автентифікації (Observer на фронтенді): компоненти підписуються на зміни сесії.
const TOKEN_KEY = 'medbook.token';
const USER_KEY = 'medbook.user';
const REDIRECT_KEY = 'medbook.redirect';

function storageGet(storage, key) {
  try { return window[storage].getItem(key); } catch { return null; }
}
function storageSet(storage, key, value) {
  try {
    if (value === null || value === undefined) window[storage].removeItem(key);
    else window[storage].setItem(key, value);
  } catch { /* приватний режим або заборонене сховище — працюємо без збереження */ }
}

/** Стартова сторінка для кожної ролі. */
export function homeFor(role) {
  if (role === 'admin') return '/admin';
  if (role === 'doctor') return '/doctor/schedule';
  if (role === 'patient') return '/my/appointments';
  return '/';
}

class AuthStore {
  #listeners = new Set();

  constructor() {
    this.token = storageGet('localStorage', TOKEN_KEY);
    try {
      this.user = JSON.parse(storageGet('localStorage', USER_KEY) || 'null');
    } catch {
      this.user = null;
    }
    if (!this.token) this.user = null;
  }

  get isAuthenticated() {
    return Boolean(this.token && this.user);
  }

  get role() {
    return this.user?.role || 'guest';
  }

  subscribe(listener) {
    this.#listeners.add(listener);
    return () => this.#listeners.delete(listener);
  }

  #notify() {
    for (const listener of this.#listeners) listener(this);
  }

  setSession(token, user) {
    this.token = token;
    this.user = user;
    storageSet('localStorage', TOKEN_KEY, token);
    storageSet('localStorage', USER_KEY, JSON.stringify(user));
    this.#notify();
  }

  updateUser(user) {
    this.user = { ...this.user, ...user };
    storageSet('localStorage', USER_KEY, JSON.stringify(this.user));
    this.#notify();
  }

  clear() {
    this.token = null;
    this.user = null;
    storageSet('localStorage', TOKEN_KEY, null);
    storageSet('localStorage', USER_KEY, null);
    this.#notify();
  }

  setRedirect(path) {
    storageSet('sessionStorage', REDIRECT_KEY, path);
  }

  takeRedirect() {
    const value = storageGet('sessionStorage', REDIRECT_KEY);
    storageSet('sessionStorage', REDIRECT_KEY, null);
    return value;
  }
}

export const auth = new AuthStore();
