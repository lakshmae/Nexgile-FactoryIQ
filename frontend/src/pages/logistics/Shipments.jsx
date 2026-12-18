import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Truck } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { projectService } from '../../services/projectService';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import SearchBar from '../../components/common/SearchBar';
import { ErrorBanner } from '../../components/common/Loading';

export default function Shipments() {
  const { user } = useAuth();
  const canWrite = hasAnyRole(user, ['Logistics Manager', 'Supply Chain Manager']);

  const [shipments, setShipments] = useState({ items: [], total: 0, total_pages: 1 });
  const [projects, setProjects] = useState([]);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    project_id: '', carrier: 'DHL Express', tracking_number: '', origin: '', destination: '',
    dispatch_date: new Date().toISOString().slice(0, 10), expected_delivery_date: '',
    status: 'Created', customs_status: 'Cleared', delivery_exception: '', package_count: 1, weight_kg: 25,
  });

  const loadShipments = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await api.get('/api/shipments', {
        params: { page, page_size: 15, search: search || undefined, status: statusFilter || undefined },
      });
      setShipments(data);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load shipments.'));
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter]);

  useEffect(() => {
    loadShipments();
  }, [loadShipments]);

  useEffect(() => {
    projectService.list({ page_size: 100 }).then((res) => setProjects(res.items || [])).catch(() => {});
  }, []);

  const openCreate = () => {
    setEditing(null);
    setForm({
      project_id: projects[0]?.id || '', carrier: 'DHL Express', tracking_number: `TRK${Math.floor(100000 + Math.random() * 899999)}`,
      origin: 'Austin, TX', destination: 'San Jose, CA', dispatch_date: new Date().toISOString().slice(0, 10),
      expected_delivery_date: '', status: 'Ready for Dispatch', customs_status: 'Export Cleared',
      delivery_exception: '', package_count: 2, weight_kg: 42.5,
    });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    setEditing(row);
    setForm({
      project_id: row.project_id,
      carrier: row.carrier,
      tracking_number: row.tracking_number || '',
      origin: row.origin || '',
      destination: row.destination || '',
      dispatch_date: row.dispatch_date || '',
      expected_delivery_date: row.expected_delivery_date || '',
      status: row.status,
      customs_status: row.customs_status || '',
      delivery_exception: row.delivery_exception || '',
      package_count: row.package_count,
      weight_kg: row.weight_kg,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        project_id: Number(form.project_id),
        package_count: Number(form.package_count),
        weight_kg: Number(form.weight_kg),
        dispatch_date: form.dispatch_date || null,
        expected_delivery_date: form.expected_delivery_date || null,
      };
      if (editing) {
        await api.put(`/api/shipments/${editing.id}`, payload);
      } else {
        await api.post('/api/shipments', payload);
      }
      setModalOpen(false);
      loadShipments();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save shipment.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Logistics & Shipment Tracking"
        subtitle="Manage dispatches, carriers, customs milestones, delivery status, and transit exceptions"
        breadcrumbs={[{ label: 'Logistics' }]}
        actions={canWrite && <Button onClick={openCreate}><Plus size={15} /> Create Shipment</Button>}
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="card">
        <div className="filter-bar">
          <SearchBar value={search} onChange={(v) => { setPage(1); setSearch(v); }} placeholder="Search shipment #, tracking #, or carrier..." />
          <select className="select" style={{ width: 200 }} value={statusFilter} onChange={(e) => { setPage(1); setStatusFilter(e.target.value); }}>
            <option value="">All Statuses</option>
            {['Created', 'Ready for Dispatch', 'Dispatched', 'In Transit', 'Out for Delivery', 'Delivered', 'Delayed', 'Returned'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        <DataTable
          loading={loading}
          data={shipments.items}
          page={page}
          totalPages={shipments.total_pages}
          total={shipments.total}
          onPageChange={setPage}
          columns={[
            { key: 'shipment_number', label: 'Shipment #', render: (r) => <strong><Truck size={13} style={{ verticalAlign: 'middle', marginRight: 5 }} />{r.shipment_number}</strong> },
            { key: 'project_name', label: 'Project' },
            { key: 'carrier', label: 'Carrier' },
            { key: 'tracking_number', label: 'Tracking #' },
            { key: 'destination', label: 'Destination' },
            { key: 'expected_delivery_date', label: 'ETA' },
            { key: 'customs_status', label: 'Customs' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            {
              key: 'actions',
              label: 'Action',
              render: (r) => canWrite && <Button size="sm" variant="secondary" onClick={() => openEdit(r)}>Update</Button>,
            },
          ]}
        />
      </div>

      <Modal
        isOpen={modalOpen}
        title={editing ? `Update Shipment ${editing.shipment_number}` : 'Create Shipment'}
        onClose={() => setModalOpen(false)}
        footer={<><Button variant="secondary" onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" form="shp-form">Save Shipment</Button></>}
      >
        <form id="shp-form" onSubmit={handleSave} className="form-grid">
          {!editing && (
            <div className="form-field full">
              <label className="form-label">Project</label>
              <select className="select" value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })} required>
                <option value="">Select project...</option>
                {projects.map((p) => <option key={p.id} value={p.id}>{p.project_code} - {p.name}</option>)}
              </select>
            </div>
          )}
          <div className="form-field"><label className="form-label">Carrier</label><input className="input" value={form.carrier} onChange={(e) => setForm({ ...form, carrier: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Tracking #</label><input className="input" value={form.tracking_number} onChange={(e) => setForm({ ...form, tracking_number: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Origin</label><input className="input" value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Destination</label><input className="input" value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} /></div>
          <div className="form-field">
            <label className="form-label">Status</label>
            <select className="select" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              {['Created', 'Ready for Dispatch', 'Dispatched', 'In Transit', 'Out for Delivery', 'Delivered', 'Delayed', 'Returned'].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div className="form-field"><label className="form-label">Customs Status</label><input className="input" value={form.customs_status} onChange={(e) => setForm({ ...form, customs_status: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Dispatch Date</label><input type="date" className="input" value={form.dispatch_date} onChange={(e) => setForm({ ...form, dispatch_date: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Expected Delivery</label><input type="date" className="input" value={form.expected_delivery_date} onChange={(e) => setForm({ ...form, expected_delivery_date: e.target.value })} /></div>
          <div className="form-field full"><label className="form-label">Delivery Exception / Notes</label><textarea className="textarea" rows={2} value={form.delivery_exception} onChange={(e) => setForm({ ...form, delivery_exception: e.target.value })} /></div>
        </form>
      </Modal>
    </div>
  );
}
