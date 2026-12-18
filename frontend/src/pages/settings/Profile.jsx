import React, { useState } from 'react';
import { KeyRound, UserCheck } from 'lucide-react';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import PageHeader from '../../components/common/PageHeader';
import Button from '../../components/common/Button';
import { ErrorBanner } from '../../components/common/Loading';

export default function Profile() {
  const { user, refreshUser } = useAuth();
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    department: user?.department || '',
  });
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '' });
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await authService.updateProfile(profileForm);
      await refreshUser();
      setMessage('Profile updated successfully.');
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update profile.'));
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await authService.changePassword(pwForm.current_password, pwForm.new_password);
      setPwForm({ current_password: '', new_password: '' });
      setMessage('Password changed successfully.');
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to change password.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Account Profile & Security Settings"
        subtitle="Manage your profile details, role context, and password"
        breadcrumbs={[{ label: 'Settings' }]}
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      {message && (
        <div className="alert alert-success">
          <span>{message}</span>
          <button type="button" onClick={() => setMessage('')} style={{ background: 'none', border: 'none', cursor: 'pointer', fontWeight: 700 }}>✕</button>
        </div>
      )}

      <div className="charts-grid">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <UserCheck size={17} /> User Profile
            </h3>
          </div>
          <form onSubmit={handleProfileSave} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div className="form-field">
              <label className="form-label">Username / Email</label>
              <input className="input" value={`${user?.username} (${user?.email})`} disabled />
            </div>
            <div className="form-field">
              <label className="form-label">Role</label>
              <input className="input" value={user?.role?.name || ''} disabled />
            </div>
            <div className="form-field">
              <label className="form-label">Full Name</label>
              <input className="input" value={profileForm.full_name} onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} required />
            </div>
            <div className="form-field">
              <label className="form-label">Phone</label>
              <input className="input" value={profileForm.phone} onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })} />
            </div>
            <div className="form-field">
              <label className="form-label">Department</label>
              <input className="input" value={profileForm.department} onChange={(e) => setProfileForm({ ...profileForm, department: e.target.value })} />
            </div>
            <div>
              <Button type="submit">Save Profile</Button>
            </div>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <KeyRound size={17} /> Change Password
            </h3>
          </div>
          <form onSubmit={handlePasswordChange} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div className="form-field">
              <label className="form-label">Current Password</label>
              <input type="password" className="input" value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} required />
            </div>
            <div className="form-field">
              <label className="form-label">New Password (min 6 chars)</label>
              <input type="password" minLength={6} className="input" value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} required />
            </div>
            <div>
              <Button type="submit">Update Password</Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
