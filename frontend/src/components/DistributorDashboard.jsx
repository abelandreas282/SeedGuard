import React, { useState } from 'react';
import secureFetch from '../utils/secureFetch';

export default function DistributorDashboard({ onLogout }) {
  const [bagId, setBagId] = useState('');
  const [fromId, setFromId] = useState('');
  const [toId, setToId] = useState('');
  const [result, setResult] = useState('');
  const [error, setError] = useState('');

  function handleLogout() {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('role');
    onLogout();
  }

  async function transferOwnership(e) {
    e.preventDefault();
    setResult('');
    setError('');
    const res = await secureFetch('http://localhost:5000/api/transfer_ownership', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bag_id: bagId, from_id: fromId, to_id: toId })
    });
    if (res.error) {
      setError('Failed to transfer ownership: ' + res.error);
      return;
    }
    const data = await res.json();
    setResult(data.success ? 'Ownership transferred!' : data.error);
  }

  return (
    <div style={{ fontFamily: 'Arial, sans-serif', background: '#f5f5f5', minHeight: '100vh' }}>
      <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" />
      <div className="container mt-5" style={{ background: '#fff', borderRadius: 12, boxShadow: '0 2px 16px #0002', padding: 32 }}>
        <div className="d-flex justify-content-between align-items-center mb-4">
          <h1>Distributor Dashboard</h1>
          <button className="btn btn-danger" onClick={handleLogout}>Logout</button>
        </div>
        <form onSubmit={transferOwnership} className="mb-4">
          <h3>Transfer Ownership to Farmer</h3>
          <div className="row g-2 mb-2">
            <div className="col"><input className="form-control" value={bagId} onChange={e => setBagId(e.target.value)} placeholder="Bag ID" required /></div>
            <div className="col"><input className="form-control" value={fromId} onChange={e => setFromId(e.target.value)} placeholder="From (Distributor ID)" required /></div>
            <div className="col"><input className="form-control" value={toId} onChange={e => setToId(e.target.value)} placeholder="To (Farmer ID)" required /></div>
            <div className="col-auto"><button className="btn btn-primary" type="submit">Transfer Ownership</button></div>
          </div>
          {result && <div className="alert alert-success mt-2">{result}</div>}
          {error && <div className="alert alert-danger mt-2">{error}</div>}
        </form>
      </div>
    </div>
  );
}
