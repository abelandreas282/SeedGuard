import React, { useState, useEffect } from 'react';
import Login from './components/Login';
import AdminDashboard from './components/AdminDashboard';
import ErrorBoundary from './components/ErrorBoundary';
import SimulationDashboard from './components/SimulationDashboard';
import FarmerDashboard from './components/FarmerDashboard';
import DistributorDashboard from './components/DistributorDashboard';

function App() {
  const [role, setRole] = useState(null);
  const [showSim, setShowSim] = useState(false);

  useEffect(() => {
    // On mount, check for JWT and role
    const token = localStorage.getItem('jwt_token');
    const storedRole = localStorage.getItem('role');
    if (token && storedRole) {
      setRole(storedRole);
    }
  }, []);

  function handleLogin(newRole) {
    setRole(newRole);
  }
  function handleLogout() {
    setRole(null);
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('role');
  }

  if (!role) {
    return <Login onLogin={handleLogin} />;
  }
  if (role === 'admin') {
    if (showSim) {
      return <SimulationDashboard onClose={() => setShowSim(false)} />;
    }
    return (
      <ErrorBoundary>
        <div>
          <button className="btn btn-secondary mb-3" style={{position:'absolute',top:10,right:10}} onClick={() => setShowSim(true)}>
            Open SMS/USSD Simulation
          </button>
          <AdminDashboard onLogout={handleLogout} />
        </div>
      </ErrorBoundary>
    );
  }
  if (role === 'farmer') {
    return <FarmerDashboard onLogout={handleLogout} />;
  }
  if (role === 'distributor') {
    return <DistributorDashboard onLogout={handleLogout} />;
  }
  return <div>Unknown role. <button onClick={handleLogout}>Logout</button></div>;
}

export default App;
