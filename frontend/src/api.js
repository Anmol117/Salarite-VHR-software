const BASE = import.meta.env.VITE_API_BASE || '';

function getUser() {
  try {
    return JSON.parse(localStorage.getItem('user'));
  } catch {
    return null;
  }
}

function headers(extra = {}) {
  const user = getUser();
  const h = { 'Content-Type': 'application/json', ...extra };
  if (user?.id) h['X-User-Id'] = String(user.id);
  return h;
}

async function request(method, path, body) {
  const opts = { method, headers: headers() };
  if (body !== undefined) opts.body = JSON.stringify(body);
  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const error = new Error(err.detail || 'Request failed');
    error.status = res.status;
    throw error;
  }
  return res.json();
}

export const login = (email, password) =>
  request('POST', '/login', { email, password });

export const getHRUsers = () => request('GET', '/users/hr');

export const getTasks = () => request('GET', '/tasks');

export const createTask = (data) => request('POST', '/tasks', data);

export const updateTask = (id, data) => request('PATCH', `/tasks/${id}`, data);

export const getInterviews = () => request('GET', '/interviews');

export const createInterview = (data) => request('POST', '/interviews', data);

export const updateInterview = (id, data) =>
  request('PATCH', `/interviews/${id}`, data);
