// src/utils/secureFetch.js
export default async function secureFetch(url, options = {}) {
  const token = localStorage.getItem('jwt_token');
  options.headers = options.headers || {};
  if (token) {
    options.headers['Authorization'] = 'Bearer ' + token;
  }
  const res = await fetch(url, options);
  if (res.status === 401 || res.status === 403) {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('role');
    window.location.href = '/';
    return { error: 'Session expired or revoked' };
  }
  return res;
}
