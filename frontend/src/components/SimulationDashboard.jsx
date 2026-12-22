
import React, { useState } from 'react';
import secureFetch from '../utils/secureFetch';

function SmsSimulator() {
  const [messages, setMessages] = useState([
    { from: 'system', text: 'Send the bag ID to begin:' }
  ]);
  const [input, setInput] = useState('');
  const [step, setStep] = useState(0);
  const [session, setSession] = useState({ bagId: '', distributorId: '', farmerId: '' });
  const [error, setError] = useState('');

  const handleSend = async () => {
    setError('');
    let newMessages = [...messages, { from: 'user', text: input }];
    let reply = '';
    if (step === 0) {
      if (!input.trim()) {
        setError('Please enter a bag ID.');
        return;
      }
      setSession(s => ({ ...s, bagId: input.trim() }));
      reply = 'Enter the distributor phone number:';
      setStep(1);
    } else if (step === 1) {
      if (!/^\d{10,}$/.test(input.trim())) {
        setError('Please enter a valid distributor phone number.');
        return;
      }
      setSession(s => ({ ...s, distributorId: input.trim(), farmerId: input.trim() }));
      reply = 'Transaction verified!';
      setStep(2);
    } else {
      reply = 'Session complete.';
    }
    newMessages.push({ from: 'system', text: reply });
    setMessages(newMessages);
    setInput('');
  };

  return (
    <div className="col-md-6 border rounded p-3 mb-3" style={{ minHeight: 350 }}>
      <h5>SMS Simulation</h5>
      <div style={{ background: '#f8f9fa', minHeight: 180, padding: 10, borderRadius: 6, marginBottom: 10 }}>
        {messages.map((msg, idx) => (
          <div key={idx} style={{ textAlign: msg.from === 'user' ? 'right' : 'left' }}>
            <span
              className={msg.from === 'user' ? 'badge bg-primary' : 'badge bg-secondary'}
              style={{ color: '#212529', background: msg.from === 'user' ? '#cfe2ff' : '#e2e3e5' }}
            >
              {msg.text}
            </span>
          </div>
        ))}
      </div>
      {step < 2 && (
        <div className="input-group">
          <input
            className="form-control"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="Type your reply..."
            onKeyDown={e => e.key === 'Enter' && handleSend()}
            disabled={step >= 2}
          />
          <button className="btn btn-success" onClick={handleSend} disabled={step >= 2}>Send</button>
        </div>
      )}
      {error && <div className="alert alert-danger mt-2">{error}</div>}
    </div>
  );
}

function UssdSimulator() {
  const [prompt, setPrompt] = useState('Enter the bag ID:');
  const [input, setInput] = useState('');
  const [step, setStep] = useState(0);
  const [done, setDone] = useState(false);
  const [session, setSession] = useState({ bagId: '', distributorId: '', farmerId: '' });
  const [error, setError] = useState('');

  const handleSend = () => {
    setError('');
    if (step === 0) {
      if (!input.trim()) {
        setError('Please enter a bag ID.');
        return;
      }
      setSession(s => ({ ...s, bagId: input.trim() }));
      setPrompt('Enter the distributor phone number:');
      setStep(1);
    } else if (step === 1) {
      if (!/^\d{10,}$/.test(input.trim())) {
        setError('Please enter a valid distributor phone number.');
        return;
      }
      setSession(s => ({ ...s, distributorId: input.trim(), farmerId: input.trim() }));
      setPrompt('Transaction verified!');
      setDone(true);
    }
    setInput('');
  };

  return (
    <div className="col-md-6 border rounded p-3 mb-3" style={{ minHeight: 350 }}>
      <h5>USSD Simulation</h5>
      <div
        style={{
          background: '#f8f9fa',
          minHeight: 180,
          padding: 10,
          borderRadius: 6,
          marginBottom: 10,
          textAlign: 'center',
          fontWeight: 'bold',
          color: '#212529',
        }}
      >
        {prompt}
      </div>
      {!done && (
        <div className="input-group">
          <input
            className="form-control"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="Type your reply..."
            onKeyDown={e => e.key === 'Enter' && handleSend()}
            disabled={done}
          />
          <button className="btn btn-success" onClick={handleSend} disabled={done}>Send</button>
        </div>
      )}
      {error && <div className="alert alert-danger mt-2">{error}</div>}
    </div>
  );
}

function SimulationDashboard({ onClose }) {
  const handleClose = () => {
    if (onClose) onClose();
  };
  return (
    <div className="container mt-5">
      <div className="d-flex justify-content-between align-items-center mb-2">
        <h2>SMS/USSD Simulation</h2>
        <button
          className="btn btn-outline-secondary btn-sm"
          style={{ fontWeight: 'bold', fontSize: 22, lineHeight: 1, borderRadius: '50%', width: 36, height: 36 }}
          title="Close"
          onClick={handleClose}
        >
          ×
        </button>
      </div>
      <div className="row">
        <SmsSimulator />
        <UssdSimulator />
      </div>
    </div>
  );
}

export default SimulationDashboard;
