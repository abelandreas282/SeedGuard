import React, { useEffect, useState } from 'react';
import secureFetch from '../utils/secureFetch';

export default function AdminDashboard({ onLogout }) {
  // Log integrity verification state and handler
  const [logStatus, setLogStatus] = useState('');
  async function verifyLogChain() {
    setLogStatus('Verifying...');
    const res = await secureFetch('http://localhost:5000/api/verify_log_chain');
    if (!res.error) {
      const data = await res.json();
      setLogStatus(data.status || 'Unknown');
    } else {
      setLogStatus('Verification failed: ' + res.error);
    }
  }
  async function addSeedBatch() {
    setError('');
    setSuccess('');
    const res = await secureFetch('http://localhost:5000/api/add_seed_bag', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        bag_id: bagId,
        batch_id: batchId,
        owner_id: ownerId
      })
    });
    if (res.error) {
      setError('Failed to add batch: ' + res.error);
    } else {
      setSuccess('Batch added.');
      setBagId('');
      setBatchId('');
      setOwnerId('');
      fetchBatches();
    }
  }
  // Add Seed Batch form state
  const [bagId, setBagId] = useState('');
  const [batchId, setBatchId] = useState('');
  const [ownerId, setOwnerId] = useState('');
  const [batches, setBatches] = useState([]);
  async function fetchBatches() {
    setError('');
    const res = await secureFetch('http://localhost:5000/api/list_batches');
    if (!res.error) {
      const data = await res.json();
      setBatches(data.batches || []);
    } else {
      setError('Failed to fetch batches: ' + res.error);
    }
  }
  async function addUser() {
    setError('');
    setSuccess('');
    const res = await secureFetch('http://localhost:5000/api/add_user', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: newUserId,
        name: newName,
        phone: newPhone,
        password: newPassword,
        role: newRole
      })
    });
    if (res.error) {
      setError('Failed to add user: ' + res.error);
    } else {
      setSuccess('User added.');
      setNewUserId('');
      setNewName('');
      setNewPhone('');
      setNewPassword('');
      setNewRole('farmer');
      fetchAll();
    }
  }
  // Add User form state
  const [newUserId, setNewUserId] = useState('');
  const [newName, setNewName] = useState('');
  const [newPhone, setNewPhone] = useState('');
  const [newPassword, setNewPassword] = useState('');
  // User management state
  const [newRole, setNewRole] = useState('farmer');
  // ...existing code...

  async function changeUserRole(user_id, role) {
    setError(''); setSuccess('');
    const res = await secureFetch('http://localhost:5000/api/change_role', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id, new_role: role })
    });
    if (res.error) {
      setError('Failed to change role: ' + res.error);
    } else {
      setSuccess('Role updated.');
      fetchAll();
    }
  }
  // --- Fraud Dashboard State ---
  const [fraudDash, setFraudDash] = useState({
    fraud_heatmap: [],
    recent_alerts: [],
    high_severity_alerts: [],
    active_alerts_24h: 0,
    recent_spike_1h: 0,
    loading: false,
    error: ''
  });

  async function fetchFraudDashboard() {
    setFraudDash(s => ({ ...s, loading: true, error: '' }));
    try {
      const res = await secureFetch('http://localhost:5000/api/admin/dashboard');
      if (res.error) {
        setFraudDash(s => ({ ...s, loading: false, error: res.error }));
        return;
      }
      const data = await res.json();
      setFraudDash({ ...data, loading: false, error: '' });
    } catch (e) {
      setFraudDash(s => ({ ...s, loading: false, error: 'Failed to fetch fraud dashboard.' }));
    }
  }

  useEffect(() => {
    fetchFraudDashboard();
  }, []);

  // --- Advanced Analytics State ---
  const [advStats, setAdvStats] = useState({
    transfers: null,
    verifications: null,
    failures: null,
    loading: false,
    error: ''
  });

  async function fetchAdvancedStats() {
    setAdvStats(s => ({ ...s, loading: true, error: '' }));
    try {
      const [tRes, vRes, fRes] = await Promise.all([
        secureFetch('http://localhost:5000/api/admin/stats/transfers'),
        secureFetch('http://localhost:5000/api/admin/stats/verifications'),
        secureFetch('http://localhost:5000/api/admin/stats/failures'),
      ]);
      const tData = tRes.error ? null : await tRes.json();
      const vData = vRes.error ? null : await vRes.json();
      const fData = fRes.error ? null : await fRes.json();
      setAdvStats({
        transfers: tData,
        verifications: vData,
        failures: fData,
        loading: false,
        error: tRes.error || vRes.error || fRes.error || ''
      });
    } catch (e) {
      setAdvStats(s => ({ ...s, loading: false, error: 'Failed to fetch advanced stats.' }));
    }
  }

  useEffect(() => {
    fetchAdvancedStats();
  }, []);

  // ...existing code for the rest of the component (batches, users, metrics, rendering, etc.)...
  const [activity, setActivity] = useState([]);
  const [activityRaw, setActivityRaw] = useState('');
  const [activityFilter, setActivityFilter] = useState('');
  const [users, setUsers] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  function handleLogout() {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('role');
    onLogout();
  }

  useEffect(() => {
    fetchAll();
    fetchBatches();
  }, [activityFilter]);

  async function fetchAll() {
    setLoading(true);
    setError('');
    setSuccess('');
    // Activity
    let url = 'http://localhost:5000/api/activity_feed';
    if (activityFilter) url += `?filter=${activityFilter}`;
    const resA = await secureFetch(url);
    if (!resA.error) {
      const dataA = await resA.json();
      setActivity(dataA.activity || []);
      setActivityRaw(JSON.stringify(dataA.activity, null, 2));
    }
    // Users
    const resU = await secureFetch('http://localhost:5000/api/list_users');
    if (!resU.error) {
      const dataU = await resU.json();
      setUsers(dataU.users || []);
    }
    // Sessions
    const resS = await secureFetch('http://localhost:5000/api/list_sessions');
    if (!resS.error) {
      const dataS = await resS.json();
      setSessions(dataS.sessions || []);
    }
    if (resA.error || resU.error || resS.error) setError(resA.error || resU.error || resS.error);
    setLoading(false);
  }

  async function revokeSession(session_id) {
    setError(''); setSuccess('');
    const res = await secureFetch('http://localhost:5000/api/revoke_session', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id })
    });
    if (res.error) {
      setError('Failed to revoke session: ' + res.error);
    } else {
      setSuccess('Session revoked.');
      fetchAll();
    }
  }

  async function removeUser(user_id) {
    setError(''); setSuccess('');
    const res = await secureFetch('http://localhost:5000/api/remove_user', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id })
    });
    if (res.error) {
      setError('Failed to remove user: ' + res.error);
    } else {
      setSuccess('User removed.');
      fetchAll();
    }
  }

  // --- Analytics & Metrics ---
  const [metrics, setMetrics] = useState([]);
  const [metricsLoading, setMetricsLoading] = useState(false);
  const [metricsError, setMetricsError] = useState('');
  const [metricsEventType, setMetricsEventType] = useState('');
  const [metricsStart, setMetricsStart] = useState('');
  const [metricsEnd, setMetricsEnd] = useState('');
  async function fetchMetrics() {
    setMetricsLoading(true); setMetricsError('');
    let url = 'http://localhost:5000/api/metrics?';
    if (metricsEventType) url += `event_type=${encodeURIComponent(metricsEventType)}&`;
    if (metricsStart) url += `start=${encodeURIComponent(metricsStart)}&`;
    if (metricsEnd) url += `end=${encodeURIComponent(metricsEnd)}&`;
    const res = await secureFetch(url);
    if (!res.error) {
      const data = await res.json();
      setMetrics(data.metrics || []);
    } else {
      setMetricsError('Failed to fetch metrics: ' + res.error);
    }
    setMetricsLoading(false);
  }

  return (
    <div style={{ fontFamily: 'Arial, sans-serif', background: '#f5f5f5', minHeight: '100vh' }}>
      <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" />
      <div className="container mt-5" style={{ background: '#fff', borderRadius: 12, boxShadow: '0 2px 16px #0002', padding: 32 }}>
        {/* Fraud Dashboard Section */}
        <div className="mb-4">
          <h3>Fraud Dashboard</h3>
          {fraudDash.loading && <div>Loading fraud dashboard...</div>}
          {fraudDash.error && <div className="alert alert-danger">{fraudDash.error}</div>}
          <div className="row g-3">
            {/* Heatmap (simple bar chart by day) */}
            <div className="col-md-6">
              <div className="card border-danger mb-3">
                <div className="card-body">
                  <h5 className="card-title">Fraud Alerts Heatmap (by Day)</h5>
                  {fraudDash.fraud_heatmap && fraudDash.fraud_heatmap.length > 0 ? (
                    <div style={{height:180, display:'flex', alignItems:'flex-end', gap:4, borderBottom:'1px solid #ccc', padding:'8px 0'}}>
                      {fraudDash.fraud_heatmap.slice(0,14).reverse().map((d, i) => {
                        const max = Math.max(...fraudDash.fraud_heatmap.map(x => x.count));
                        const h = max ? Math.round((d.count / max) * 120) : 0;
                        return (
                          <div key={d.date} style={{flex:1, display:'flex', flexDirection:'column', alignItems:'center'}}>
                            <div style={{height:h, width:18, background:'#dc3545', borderRadius:4, marginBottom:2}} title={d.count}></div>
                            <div style={{fontSize:'0.7em', writingMode:'vertical-lr', textAlign:'center'}}>{d.date.slice(5)}</div>
                          </div>
                        );
                      })}
                    </div>
                  ) : <div>No fraud alert data.</div>}
                </div>
              </div>
            </div>
            {/* Real-time metrics and alerts */}
            <div className="col-md-6">
              <div className="card border-warning mb-3">
                <div className="card-body">
                  <h5 className="card-title">Real-Time Metrics</h5>
                  <div><b>Active Alerts (24h):</b> {fraudDash.active_alerts_24h}</div>
                  <div><b>Recent Spike (1h):</b> {fraudDash.recent_spike_1h}</div>
                  <h6 className="mt-3">Recent Alerts</h6>
                  <ul className="list-group mb-2">
                    {fraudDash.recent_alerts && fraudDash.recent_alerts.length > 0 ? fraudDash.recent_alerts.map(a => (
                      <li className="list-group-item py-1 px-2" key={a.alert_id}>
                        <b>{a.type}</b> | Bag: {a.bag_id} | Severity: <span style={{color:a.severity==='high'?'#dc3545':'#ffc107'}}>{a.severity}</span> | {a.timestamp}
                      </li>
                    )) : <li className="list-group-item">No recent alerts.</li>}
                  </ul>
                  <h6>High-Severity Alerts</h6>
                  <ul className="list-group">
                    {fraudDash.high_severity_alerts && fraudDash.high_severity_alerts.length > 0 ? fraudDash.high_severity_alerts.map(a => (
                      <li className="list-group-item py-1 px-2" key={a.alert_id}>
                        <b>{a.type}</b> | Bag: {a.bag_id} | {a.timestamp}
                      </li>
                    )) : <li className="list-group-item">No high-severity alerts.</li>}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="mb-4">
          <h3>Advanced Analytics</h3>
          {advStats.loading && <div>Loading advanced stats...</div>}
          {advStats.error && <div className="alert alert-danger">{advStats.error}</div>}
          <div className="row g-3">
            {/* Transfers Card */}
            <div className="col-md-4">
              <div className="card border-primary">
                <div className="card-body">
                  <h5 className="card-title">Transfers</h5>
                  {advStats.transfers ? (
                    <>
                      <div><b>Transfers Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.transfers.per_day || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Transfers Per Week:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.transfers.per_week || {}).map(([week, count]) => (
                          <li key={week}>{week}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Transfers Per Month:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.transfers.per_month || {}).map(([month, count]) => (
                          <li key={month}>{month}: {count}</li>
                        ))}
                      </ul>
                    </>
                  ) : <div>â€”</div>}
                </div>
              </div>
            </div>
            {/* Verifications/Fraud Card */}
            <div className="col-md-4">
              <div className="card border-warning">
                <div className="card-body">
                  <h5 className="card-title">Fraud/Verifications</h5>
                  {advStats.verifications ? (
                    <>
                      <div><b>Verifications Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.verifications.per_day || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Verifications Per Week:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.verifications.per_week || {}).map(([week, count]) => (
                          <li key={week}>{week}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Verifications Per Month:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries(advStats.verifications.per_month || {}).map(([month, count]) => (
                          <li key={month}>{month}: {count}</li>
                        ))}
                      </ul>
                    </>
                  ) : <div>â€”</div>}
                </div>
              </div>
            </div>
            {/* Failures Card */}
            <div className="col-md-4">
              <div className="card border-danger">
                <div className="card-body">
                  <h5 className="card-title">Failures</h5>
                  {advStats.failures ? (
                    <>
                      <div><b>Login Failures Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries((advStats.failures.login_fail && advStats.failures.login_fail.per_day) || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Transfer Failures Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries((advStats.failures.transfer_fail && advStats.failures.transfer_fail.per_day) || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Add User Failures Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries((advStats.failures.add_user_fail && advStats.failures.add_user_fail.per_day) || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                      <div><b>Add Seed Bag Failures Per Day:</b></div>
                      <ul style={{marginBottom:0}}>
                        {Object.entries((advStats.failures.add_seed_bag_fail && advStats.failures.add_seed_bag_fail.per_day) || {}).map(([day, count]) => (
                          <li key={day}>{day}: {count}</li>
                        ))}
                      </ul>
                    </>
                  ) : <div>â€”</div>}
                </div>
              </div>
            </div>
          </div>
        </div>
        {/* Analytics & Metrics */}
        <div className="mb-4">
          <h3>Analytics &amp; Metrics</h3>
          <div className="row g-2 mb-2 align-items-end">
            <div className="col-auto">
              <label>Event Type:&nbsp;
                <select className="form-select" value={metricsEventType} onChange={e => setMetricsEventType(e.target.value)}>
                  <option value="">All</option>
                  <option value="LOGIN_SUCCESS">LOGIN_SUCCESS</option>
                  <option value="LOGIN_FAIL">LOGIN_FAIL</option>
                  <option value="ADD_USER_SUCCESS">ADD_USER_SUCCESS</option>
                  <option value="ADD_USER_FAIL">ADD_USER_FAIL</option>
                  <option value="ADD_SEED_BAG_SUCCESS">ADD_SEED_BAG_SUCCESS</option>
                  <option value="ADD_SEED_BAG_FAIL">ADD_SEED_BAG_FAIL</option>
                  <option value="TRANSFER_SUCCESS">TRANSFER_SUCCESS</option>
                  <option value="TRANSFER_FAIL">TRANSFER_FAIL</option>
                </select>
              </label>
            </div>
            <div className="col-auto">
              <label>Start (ISO): <input className="form-control" type="datetime-local" value={metricsStart} onChange={e => setMetricsStart(e.target.value)} /></label>
            </div>
            <div className="col-auto">
              <label>End (ISO): <input className="form-control" type="datetime-local" value={metricsEnd} onChange={e => setMetricsEnd(e.target.value)} /></label>
            </div>
            <div className="col-auto">
              <button className="btn btn-primary" onClick={fetchMetrics}>Fetch Metrics</button>
            </div>
          </div>
          {metricsLoading && <div>Loading metrics...</div>}
          {metricsError && <div className="alert alert-danger">{metricsError}</div>}
          <table className="table table-bordered table-sm mt-2">
            <thead>
              <tr>
                <th>Time</th><th>Event</th><th>User</th><th>Bag</th><th>Batch</th><th>Context</th>
              </tr>
            </thead>
            <tbody>
              {metrics.map(m => (
                <tr key={m.MetricID}>
                  <td>{m.Timestamp}</td>
                  <td>{m.EventType}</td>
                  <td>{m.UserID}</td>
                  <td>{m.BagID}</td>
                  <td>{m.BatchID}</td>
                  <td><pre style={{margin:0,background:'none',color:'#333',fontSize:'0.9em'}}>{m.Context}</pre></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="d-flex justify-content-between align-items-center mb-4">
          <h1>Admin Dashboard</h1>
          <button className="btn btn-danger" onClick={handleLogout}>Logout</button>
        </div>
        {loading && <div>Loading...</div>}
        {error && <div className="alert alert-danger">{error}</div>}
        {success && <div className="alert alert-success">{success}</div>}

        {/* Activity Feed */}
        <div className="mb-4">
          <h3>SIEM-lite Real-Time Activity Feed</h3>
          <label>Filter:&nbsp;
            <select className="form-select d-inline w-auto" value={activityFilter} onChange={e => setActivityFilter(e.target.value)}>
              <option value="">All</option>
              <option value="fraud">Fraud</option>
              <option value="lock">Lockout</option>
              <option value="device">New Device</option>
              <option value="transfer">Transfer</option>
              <option value="alert">Alert</option>
              <option value="fail">Fail</option>
              <option value="intrusion">Intrusion</option>
              <option value="admin">Admin</option>
              <option value="login">Login</option>
            </select>
          </label>
          <ul className="list-group mt-2" id="feed-list">
            {activity.map((entry, idx) => (
              <li className="list-group-item" key={idx}>{entry.file ? `[${entry.file}] ` : ''}{entry.line}</li>
            ))}
          </ul>
          <details style={{ marginTop: 10 }}>
            <summary>Show Raw Activity Feed JSON (Debug)</summary>
            <pre style={{ background: '#222', color: '#eee', padding: 10 }}>{activityRaw}</pre>
          </details>
        </div>

        {/* Session Management */}
        <div className="mb-4">
          <h3>Active Sessions</h3>
          <button className="btn btn-secondary mb-2" onClick={fetchAll}>Refresh Sessions</button>
          <table className="table table-bordered" id="sessions-table">
            <thead><tr><th>Session ID</th><th>User ID</th><th>Issued At</th><th>Last Activity</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {sessions.map(sess => (
                <tr key={sess.session_id}>
                  <td>{sess.session_id}</td>
                  <td>{sess.user_id}</td>
                  <td>{sess.issued_at}</td>
                  <td>{sess.last_activity}</td>
                  <td>{sess.status}</td>
                  <td>{sess.status === 'active' ? <button className="btn btn-danger btn-sm" onClick={() => revokeSession(sess.session_id)}>Revoke</button> : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* User Management */}
        <div className="mb-4">
          <h3>Manage Users</h3>
          <button className="btn btn-secondary mb-2" onClick={fetchAll}>Refresh List</button>
          <table className="table table-bordered" id="users-table">
            <thead><tr><th>User ID</th><th>Role</th><th>Name</th><th>Phone</th><th>Action</th><th>RBAC</th></tr></thead>
            <tbody>
              {users.map(user => (
                <tr key={user.user_id}>
                  <td>{user.user_id}</td>
                  <td>{user.role}</td>
                  <td>{user.name}</td>
                  <td>{user.phone}</td>
                  <td><button className="btn btn-danger btn-sm" onClick={() => removeUser(user.user_id)}>Remove</button></td>
                  <td>
                    {user.role !== 'admin' && <button className="btn btn-info btn-sm me-1" onClick={() => changeUserRole(user.user_id, 'admin')}>Promote to Admin</button>}
                    {user.role !== 'farmer' && <button className="btn btn-secondary btn-sm" onClick={() => changeUserRole(user.user_id, 'farmer')}>Demote to Farmer</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <h4>Add User</h4>
          <div className="row g-2 mb-2">
            <div className="col">
              <select className="form-select" value={newRole} onChange={e => setNewRole(e.target.value)}>
                <option value="farmer">Farmer</option>
                <option value="distributor">Distributor</option>
              </select>
            </div>
            <div className="col"><input className="form-control" value={newUserId} onChange={e => setNewUserId(e.target.value)} placeholder="User ID" /></div>
            <div className="col"><input className="form-control" value={newName} onChange={e => setNewName(e.target.value)} placeholder="Name" /></div>
            <div className="col"><input className="form-control" value={newPhone} onChange={e => setNewPhone(e.target.value)} placeholder="Phone" /></div>
            <div className="col"><input className="form-control" type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} placeholder="Password" /></div>
            <div className="col-auto"><button className="btn btn-success" onClick={addUser}>Add User</button></div>
          </div>
        </div>
        {/* Batch Management */}
        <div className="mb-4">
          <h3>Seed Batches</h3>
          <button className="btn btn-secondary mb-2" onClick={fetchBatches}>Refresh List</button>
          <table className="table table-bordered" id="batches-table">
            <thead><tr><th>Bag ID</th><th>Batch ID</th><th>Owner ID</th><th>Status</th><th>Created At</th></tr></thead>
            <tbody>
              {batches.map(batch => (
                <tr key={batch.bag_id}>
                  <td>{batch.bag_id}</td>
                  <td>{batch.batch_id}</td>
                  <td>{batch.owner_id}</td>
                  <td>{batch.status}</td>
                  <td>{batch.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {/* Add Seed Batch */}
        <div className="mb-4">
          <h3>Add New Seed Batch</h3>
          <div className="row g-2 mb-2">
            <div className="col"><input className="form-control" value={bagId} onChange={e => setBagId(e.target.value)} placeholder="Bag ID" /></div>
            <div className="col"><input className="form-control" value={batchId} onChange={e => setBatchId(e.target.value)} placeholder="Batch ID" /></div>
            <div className="col"><input className="form-control" value={ownerId} onChange={e => setOwnerId(e.target.value)} placeholder="Owner ID (Distributor)" /></div>
            <div className="col-auto"><button className="btn btn-success" onClick={addSeedBatch}>Add Batch</button></div>
          </div>
        </div>
        {/* Log Integrity Verification */}
        <div className="mb-4">
          <button className="btn btn-warning mb-3" onClick={verifyLogChain}>Verify Log Integrity</button>
          <span style={{ marginLeft: 10, fontWeight: 'bold' }}>{logStatus}</span>
        </div>
      </div>
    </div>
  );
}

