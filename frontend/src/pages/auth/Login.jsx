import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Factory, Lock, User } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import Button from '../../components/common/Button';
import { ErrorBanner } from '../../components/common/Loading';

const DEMO_USERS = [
  { label: 'Super Admin', username: 'admin' },
  { label: 'Customer (VoltDrive)', username: 'customer_volt' },
  { label: 'Project Mgr', username: 'pm_lead' },
  { label: 'Engineering Mgr', username: 'eng_mgr' },
  { label: 'Production Mgr', username: 'prod_mgr' },
  { label: 'Quality Mgr', username: 'qa_mgr' },
  { label: 'Supply Chain', username: 'scm_mgr' },
  { label: 'Logistics', username: 'log_mgr' },
  { label: 'Service Mgr', username: 'svc_mgr' },
];

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate('/');
    } catch (err) {
      setError(getErrorMessage(err, 'Invalid login credentials.'));
    } finally {
      setSubmitting(false);
    }
  };

  const quickFill = (uname) => {
    setUsername(uname);
    setPassword('FactoryIQ@2026');
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 22 }}>
          <div className="brand-icon" style={{ width: 42, height: 42 }}>
            <Factory size={24} />
          </div>
          <div>
            <h1 style={{ fontSize: 20, fontWeight: 700, color: 'var(--text-primary)' }}>
              Nexgile–FactoryIQ
            </h1>
            <p style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>
              Manufacturing Excellence Portal
            </p>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError('')} />

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="form-field">
            <label className="form-label">Username or Email</label>
            <div style={{ position: 'relative' }}>
              <User size={15} style={{ position: 'absolute', left: 11, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                type="text"
                className="input"
                style={{ paddingLeft: 34 }}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin or admin@factoryiq.local"
                required
              />
            </div>
          </div>

          <div className="form-field">
            <label className="form-label">Password</label>
            <div style={{ position: 'relative' }}>
              <Lock size={15} style={{ position: 'absolute', left: 11, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                type="password"
                className="input"
                style={{ paddingLeft: 34 }}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                required
              />
            </div>
          </div>

          <Button type="submit" disabled={submitting} style={{ width: '100%', padding: '10px 16px', marginTop: 4 }}>
            {submitting ? 'Signing in...' : 'Sign In to Portal'}
          </Button>
        </form>

        <div className="demo-accounts-box">
          <div style={{ fontWeight: 600, marginBottom: 6, color: 'var(--text-secondary)' }}>
            Development Demo Accounts (password: <code>FactoryIQ@2026</code>):
          </div>
          <div>
            {DEMO_USERS.map((u) => (
              <button key={u.username} type="button" className="demo-pill-btn" onClick={() => quickFill(u.username)}>
                {u.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
