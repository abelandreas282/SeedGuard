import React, { useState } from 'react';

export default function Login({ onLogin }) {
  const [userId, setUserId] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('admin');
  const [error, setError] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    try {
      const res = await fetch('http://localhost:5000/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, password })
      });
      const data = await res.json();
      if (res.ok && data.token && data.role === role) {
        localStorage.setItem('jwt_token', data.token);
        localStorage.setItem('role', data.role);
        onLogin(data.role);
      } else {
        setError(data.error || 'Login failed.');
      }
    } catch (err) {
      setError('Network error');
    }
  }

  return (
    <div
      style={{
        fontFamily: 'Arial, sans-serif',
        background: '#f5f5f5',
        minHeight: '100vh',
        width: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 24
      }}
    >
      <link
        rel="stylesheet"
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css"
      />
      <div
        id="login-box"
        style={{
          background: '#fff',
          padding: 30,
          margin: 0,
          width: '100%',
          maxWidth: 340,
          borderRadius: 12,
          boxShadow: '0 2px 16px #0002'
        }}
      >
        <h2>SeedGuard Login</h2>
        {error && <div id="error" style={{ color: '#c00', marginBottom: 10 }}>{error}</div>}
        <form onSubmit={handleSubmit}>
          <select
            id="role"
            className="form-select mb-2"
            value={role}
            onChange={e => setRole(e.target.value)}
          >
            <option value="admin">Admin</option>
            <option value="distributor">Distributor</option>
            <option value="farmer">Farmer</option>
          </select>
          <input
            className="form-control mb-2"
            value={userId}
            onChange={e => setUserId(e.target.value)}
            placeholder="User ID"
            required
          />
          <input
            className="form-control mb-2"
            type="password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            placeholder="Password"
            required
          />
          <button className="btn btn-primary w-100" type="submit">Login</button>
        </form>
      </div>
    </div>
  );
}