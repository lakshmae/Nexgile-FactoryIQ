import React, { useCallback, useEffect, useState } from 'react';
import { Building2, Factory, Plus, UserPlus } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import PageHeader from '../../components/common/PageHeader';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import { ErrorBanner } from '../../components/common/Loading';

export default function UserManagement() {
  const [tab, setTab] = useState('users');
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalType, setModalType] = useState(null);
  const [form, setForm] = useState({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [uRes, rRes, cRes, fRes] = await Promise.all([
        api.get('/api/users', { params: { page_size: 100 } }),
        api.get('/api/roles'),
        api.get('/api/customers', { params: { page_size: 100 } }),
        api.get('/api/facilities', { params: { page_size: 100 } }),
      ]);
      setUsers(uRes.data?.items || []);
      setRoles(rRes.data || []);
      setCustomers(cRes.data?.items || []);
      setFacilities(fRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load administration records.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const openModal = (type) => {
    if (type === 'user') {
      setForm({ username: '', email: '', full_name: '', password: 'FactoryIQ@2026', role_id: roles[0]?.id || '', customer_id: '', facility_id: '', department: '' });
    } else if (type === 'customer') {
      setForm({ code: `CUST-${Math.floor(100 + Math.random() * 899)}`, name: '', industry: '', contact_name: '', contact_email: '', country: 'USA' });
    } else if (type === 'facility') {
      setForm({ code: `FAC-${Math.floor(100 + Math.random() * 899)}`, name: '', city: '', country: 'USA', manager_name: '', capacity_units_per_day: 2000 });
    }
    setModalType(type);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      if (modalType === 'user') {
        await api.post('/api/users', {
          ...form,
          role_id: Number(form.role_id),
          customer_id: form.customer_id ? Number(form.customer_id) : null,
          facility_id: form.facility_id ? Number(form.facility_id) : null,
        });
      } else if (modalType === 'customer') {
        await api.post('/api/customers', form);
      } else if (modalType === 'facility') {
        await api.post('/api/facilities', { ...form, capacity_units_per_day: Number(form.capacity_units_per_day) });
      }
      setModalType(null);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save record.'));
    }
  };

  const toggleUserActive = async (u) => {
    try {
      await api.put(`/api/users/${u.id}`, { is_active: !u.is_active });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update user status.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="User, Customer & Facility Administration"
        subtitle="Manage portal accounts, 12 role-based access profiles, customer organizations, and manufacturing plants"
        breadcrumbs={[{ label: 'User Management' }]}
        actions={
          <div className="actions-row">
            <Button variant="secondary" onClick={() => openModal('customer')}><Building2 size={14} /> Add Customer</Button>
            <Button variant="secondary" onClick={() => openModal('facility')}><Factory size={14} /> Add Facility</Button>
            <Button onClick={() => openModal('user')}><UserPlus size={14} /> Register User</Button>
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'users' ? 'active' : ''}`} onClick={() => setTab('users')}>Users ({users.length})</button>
        <button className={`tab-btn ${tab === 'customers' ? 'active' : ''}`} onClick={() => setTab('customers')}>Customers ({customers.length})</button>
        <button className={`tab-btn ${tab === 'facilities' ? 'active' : ''}`} onClick={() => setTab('facilities')}>Facilities ({facilities.length})</button>
        <button className={`tab-btn ${tab === 'roles' ? 'active' : ''}`} onClick={() => setTab('roles')}>Roles ({roles.length})</button>
      </div>

      {tab === 'users' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={users}
            columns={[
              { key: 'username', label: 'Username', render: (r) => <strong>{r.username}</strong> },
              { key: 'full_name', label: 'Full Name' },
              { key: 'email', label: 'Email' },
              { key: 'role', label: 'Role', render: (r) => <span className="badge badge-blue">{r.role?.name}</span> },
              { key: 'customer', label: 'Organization', render: (r) => r.customer?.name || r.facility?.name || 'Internal' },
              { key: 'is_active', label: 'Status', render: (r) => <StatusBadge status={r.is_active ? 'Active' : 'Blocked'} /> },
              {
                key: 'actions',
                label: 'Action',
                render: (r) => (
                  <Button size="sm" variant="secondary" onClick={() => toggleUserActive(r)}>
                    {r.is_active ? 'Deactivate' : 'Activate'}
                  </Button>
                ),
              },
            ]}
          />
        </div>
      )}

      {tab === 'customers' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={customers}
            columns={[
              { key: 'code', label: 'Code', render: (r) => <strong>{r.code}</strong> },
              { key: 'name', label: 'Organization' },
              { key: 'industry', label: 'Industry' },
              { key: 'contact_name', label: 'Contact' },
              { key: 'contact_email', label: 'Email' },
              { key: 'country', label: 'Country' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'facilities' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={facilities}
            columns={[
              { key: 'code', label: 'Code', render: (r) => <strong>{r.code}</strong> },
              { key: 'name', label: 'Facility Name' },
              { key: 'city', label: 'City' },
              { key: 'country', label: 'Country' },
              { key: 'manager_name', label: 'Plant Manager' },
              { key: 'capacity_units_per_day', label: 'Daily Capacity' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'roles' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={roles}
            columns={[
              { key: 'id', label: 'ID' },
              { key: 'name', label: 'Role Name', render: (r) => <strong>{r.name}</strong> },
              { key: 'description', label: 'Access Scope' },
            ]}
          />
        </div>
      )}

      <Modal isOpen={Boolean(modalType)} title={`Create ${modalType?.toUpperCase() || ''}`} onClose={() => setModalType(null)} footer={<><Button variant="secondary" onClick={() => setModalType(null)}>Cancel</Button><Button type="submit" form="admin-form">Save</Button></>}>
        <form id="admin-form" onSubmit={handleSave} className="form-grid">
          {modalType === 'user' && (
            <>
              <div className="form-field"><label className="form-label">Username</label><input className="input" value={form.username || ''} onChange={(e) => setForm({ ...form, username: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Full Name</label><input className="input" value={form.full_name || ''} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Email</label><input type="email" className="input" value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Temporary Password</label><input type="password" className="input" value={form.password || ''} onChange={(e) => setForm({ ...form, password: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Role</label><select className="select" value={form.role_id || ''} onChange={(e) => setForm({ ...form, role_id: e.target.value })} required>{roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select></div>
              <div className="form-field"><label className="form-label">Customer Org (if Customer)</label><select className="select" value={form.customer_id || ''} onChange={(e) => setForm({ ...form, customer_id: e.target.value })}><option value="">Internal User</option>{customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
            </>
          )}
          {modalType === 'customer' && (
            <>
              <div className="form-field"><label className="form-label">Code</label><input className="input" value={form.code || ''} onChange={(e) => setForm({ ...form, code: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Company Name</label><input className="input" value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Industry</label><input className="input" value={form.industry || ''} onChange={(e) => setForm({ ...form, industry: e.target.value })} /></div>
              <div className="form-field"><label className="form-label">Contact Email</label><input type="email" className="input" value={form.contact_email || ''} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} /></div>
            </>
          )}
          {modalType === 'facility' && (
            <>
              <div className="form-field"><label className="form-label">Code</label><input className="input" value={form.code || ''} onChange={(e) => setForm({ ...form, code: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Facility Name</label><input className="input" value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">City</label><input className="input" value={form.city || ''} onChange={(e) => setForm({ ...form, city: e.target.value })} /></div>
              <div className="form-field"><label className="form-label">Daily Capacity</label><input type="number" className="input" value={form.capacity_units_per_day || 2000} onChange={(e) => setForm({ ...form, capacity_units_per_day: e.target.value })} /></div>
            </>
          )}
        </form>
      </Modal>
    </div>
  );
}
