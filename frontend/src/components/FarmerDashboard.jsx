import React, { useState, useEffect } from 'react';
import secureFetch from '../utils/secureFetch';

export default function FarmerDashboard({ onLogout }) {
  const [bagId, setBagId] = useState('');
  const [distributorId, setDistributorId] = useState('');
  const [farmerId, setFarmerId] = useState('');
  const [claimResult, setClaimResult] = useState('');
  const [batches, setBatches] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  function handleLogout() {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('role');
    onLogout();
  }

  async function claimOwnership(e) {
    e.preventDefault();
    setClaimResult('');
    setError('');
    setLoading(true);
    const res = await secureFetch('http://localhost:5000/api/transfer_ownership', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bag_id: bagId, from_id: distributorId, to_id: farmerId })
    });
    if (res.error) {
      setError('Failed to claim ownership: ' + res.error);
      setLoading(false);
      return;
    }
    const data = await res.json();
    setClaimResult(data.success ? 'Ownership claimed!' : data.error);
    setLoading(false);
  }

  useEffect(() => {
    async function fetchBatches() {
      setError('');
      setLoading(true);
      const res = await secureFetch('http://localhost:5000/api/list_batches');
      if (res.error) {
        setError('Failed to fetch batches: ' + res.error);
        setLoading(false);
        return;
      }
      const data = await res.json();
      setBatches(data.batches || []);
      setLoading(false);
    }
    fetchBatches();
  }, []);

  return (
    <div style={{ fontFamily: 'Arial, sans-serif', background: '#f5f5f5', minHeight: '100vh' }}>
      <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" />
      <div className="container mt-5" style={{ background: '#fff', borderRadius: 12, boxShadow: '0 2px 16px #0002', padding: 32 }}>
        <div className="d-flex justify-content-between align-items-center mb-4">
          <h1>Farmer Dashboard</h1>
          <button className="btn btn-danger" onClick={handleLogout}>Logout</button>
        </div>
        {loading && <div>Loading...</div>}
        {error && <div className="alert alert-danger">{error}</div>}
        <h3>Claim Seed Ownership</h3>
        <form onSubmit={claimOwnership} className="mb-4">
          <div className="row g-2 mb-2">
            <div className="col"><input className="form-control" value={bagId} onChange={e => setBagId(e.target.value)} placeholder="Bag ID" required /></div>
            <div className="col"><input className="form-control" value={distributorId} onChange={e => setDistributorId(e.target.value)} placeholder="Distributor ID (Current Owner)" required /></div>
            <div className="col"><input className="form-control" value={farmerId} onChange={e => setFarmerId(e.target.value)} placeholder="Farmer ID (Your ID)" required /></div>
            <div className="col-auto"><button className="btn btn-primary" type="submit">Claim Ownership</button></div>
          </div>
        </form>
        {claimResult && <div className="alert alert-success">{claimResult}</div>}
        <h3>Available Seed Batches</h3>
        <table className="table table-bordered"><thead><tr><th>Batch ID</th><th>Variety</th><th>Quantity</th></tr></thead><tbody>
          {batches.map(batch => (
            <tr key={batch.batch_id}>
              <td>{batch.batch_id}</td>
              <td>{batch.variety}</td>
              <td>{batch.quantity}</td>
            </tr>
          ))}
        </tbody></table>
      </div>
    </div>
  );
}
