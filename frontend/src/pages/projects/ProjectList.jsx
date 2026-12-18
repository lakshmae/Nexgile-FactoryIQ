import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Trash2, Edit2, Eye } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { projectService } from '../../services/projectService';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import SearchBar from '../../components/common/SearchBar';
import Button from '../../components/common/Button';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Modal from '../../components/common/Modal';
import ConfirmDialog from '../../components/common/ConfirmDialog';
import { ErrorBanner } from '../../components/common/Loading';

const INITIAL_FORM = {
  project_code: '',
  name: '',
  customer_id: '',
  description: '',
  project_manager_id: '',
  facility_id: '',
  start_date: '',
  expected_end_date: '',
  status: 'On Track',
  priority: 'Medium',
  progress_percentage: 0,
  stage: 'R&D',
};

export default function ProjectList() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const canEdit = hasAnyRole(user, ['Project Manager', 'Engineering Manager']);

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [customers, setCustomers] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [managers, setManagers] = useState([]);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [saving, setSaving] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await projectService.list({
        page,
        page_size: 12,
        search: search || undefined,
        status: statusFilter || undefined,
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 1);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to fetch projects.'));
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter]);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    if (!canEdit) return;
    Promise.all([
      api.get('/api/customers', { params: { page_size: 100 } }),
      api.get('/api/facilities', { params: { page_size: 100 } }),
      api.get('/api/users', { params: { page_size: 100 } }),
    ])
      .then(([cRes, fRes, uRes]) => {
        setCustomers(cRes.data?.items || []);
        setFacilities(fRes.data?.items || []);
        setManagers(uRes.data?.items || []);
      })
      .catch(() => {});
  }, [canEdit]);

  const openCreate = () => {
    setEditing(null);
    setForm({
      ...INITIAL_FORM,
      project_code: `PRJ-2026-${Math.floor(200 + Math.random() * 799)}`,
      customer_id: customers[0]?.id || '',
      facility_id: facilities[0]?.id || '',
    });
    setModalOpen(true);
  };

  const openEdit = (p, e) => {
    e.stopPropagation();
    setEditing(p);
    setForm({
      project_code: p.project_code,
      name: p.name,
      customer_id: p.customer_id,
      description: p.description || '',
      project_manager_id: p.project_manager_id || '',
      facility_id: p.facility_id || '',
      start_date: p.start_date || '',
      expected_end_date: p.expected_end_date || '',
      status: p.status,
      priority: p.priority,
      progress_percentage: p.progress_percentage,
      stage: p.stage,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const payload = {
        ...form,
        customer_id: Number(form.customer_id),
        project_manager_id: form.project_manager_id ? Number(form.project_manager_id) : null,
        facility_id: form.facility_id ? Number(form.facility_id) : null,
        progress_percentage: Number(form.progress_percentage),
        start_date: form.start_date || null,
        expected_end_date: form.expected_end_date || null,
      };
      if (editing) {
        await projectService.update(editing.id, payload);
      } else {
        await projectService.create(payload);
      }
      setModalOpen(false);
      loadProjects();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save project.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await projectService.remove(deleteTarget.id);
      setDeleteTarget(null);
      loadProjects();
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete project.'));
      setDeleteTarget(null);
    }
  };

  const columns = [
    { key: 'project_code', label: 'Code', render: (r) => <strong>{r.project_code}</strong> },
    { key: 'name', label: 'Project Name' },
    { key: 'customer_name', label: 'Customer' },
    { key: 'stage', label: 'Stage' },
    { key: 'facility_name', label: 'Site' },
    { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
    { key: 'priority', label: 'Priority', render: (r) => <StatusBadge status={r.priority} /> },
    {
      key: 'progress_percentage',
      label: 'Progress',
      render: (r) => (
        <div style={{ minWidth: 100 }}>
          <div style={{ fontSize: 12, marginBottom: 3 }}>{r.progress_percentage}%</div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${r.progress_percentage}%` }} />
          </div>
        </div>
      ),
    },
    {
      key: 'actions',
      label: 'Actions',
      render: (r) => (
        <div className="actions-row" onClick={(e) => e.stopPropagation()}>
          <Button variant="secondary" size="sm" onClick={() => navigate(`/projects/${r.id}`)}>
            <Eye size={13} /> Open
          </Button>
          {canEdit && (
            <>
              <Button variant="secondary" size="sm" onClick={(e) => openEdit(r, e)}>
                <Edit2 size={13} />
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setDeleteTarget(r)}>
                <Trash2 size={13} color="#dc2626" />
              </Button>
            </>
          )}
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Program & Project Portfolio"
        subtitle="Manage R&D, NPI, and production programs across customer accounts and facilities"
        breadcrumbs={[{ label: 'Projects' }]}
        actions={
          canEdit && (
            <Button onClick={openCreate}>
              <Plus size={16} /> New Project
            </Button>
          )
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="card">
        <div className="filter-bar">
          <SearchBar
            value={search}
            onChange={(val) => {
              setPage(1);
              setSearch(val);
            }}
            placeholder="Search by project code or name..."
          />
          <select
            className="select"
            style={{ width: 180 }}
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
          >
            <option value="">All Statuses</option>
            <option value="On Track">On Track</option>
            <option value="At Risk">At Risk</option>
            <option value="Delayed">Delayed</option>
            <option value="Completed">Completed</option>
          </select>
        </div>

        <DataTable
          columns={columns}
          data={items}
          loading={loading}
          page={page}
          totalPages={totalPages}
          total={total}
          onPageChange={setPage}
          onRowClick={(row) => navigate(`/projects/${row.id}`)}
        />
      </div>

      <Modal
        isOpen={modalOpen}
        title={editing ? `Edit Project: ${editing.project_code}` : 'Create New Project'}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" form="project-form" disabled={saving}>
              {saving ? 'Saving...' : editing ? 'Update Project' : 'Create Project'}
            </Button>
          </>
        }
      >
        <form id="project-form" onSubmit={handleSave} className="form-grid">
          <div className="form-field">
            <label className="form-label">Project Code</label>
            <input
              className="input"
              value={form.project_code}
              disabled={Boolean(editing)}
              onChange={(e) => setForm({ ...form, project_code: e.target.value })}
              required
            />
          </div>
          <div className="form-field">
            <label className="form-label">Project Name</label>
            <input
              className="input"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              required
            />
          </div>
          <div className="form-field">
            <label className="form-label">Customer</label>
            <select
              className="select"
              value={form.customer_id}
              onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
              required
            >
              <option value="">Select customer...</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Manufacturing Site</label>
            <select
              className="select"
              value={form.facility_id}
              onChange={(e) => setForm({ ...form, facility_id: e.target.value })}
            >
              <option value="">Select facility...</option>
              {facilities.map((f) => (
                <option key={f.id} value={f.id}>{f.name}</option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Project Manager</label>
            <select
              className="select"
              value={form.project_manager_id}
              onChange={(e) => setForm({ ...form, project_manager_id: e.target.value })}
            >
              <option value="">Select manager...</option>
              {managers.map((m) => (
                <option key={m.id} value={m.id}>{m.full_name} ({m.role?.name})</option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Stage</label>
            <select className="select" value={form.stage} onChange={(e) => setForm({ ...form, stage: e.target.value })}>
              <option value="R&D">R&D</option>
              <option value="NPI">NPI</option>
              <option value="Production">Production</option>
              <option value="After-Sales">After-Sales</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Status</label>
            <select className="select" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="On Track">On Track</option>
              <option value="At Risk">At Risk</option>
              <option value="Delayed">Delayed</option>
              <option value="Completed">Completed</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Priority</label>
            <select className="select" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Start Date</label>
            <input type="date" className="input" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Expected End Date</label>
            <input type="date" className="input" value={form.expected_end_date} onChange={(e) => setForm({ ...form, expected_end_date: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Progress (%)</label>
            <input
              type="number"
              min="0"
              max="100"
              className="input"
              value={form.progress_percentage}
              onChange={(e) => setForm({ ...form, progress_percentage: e.target.value })}
            />
          </div>
          <div className="form-field full">
            <label className="form-label">Description</label>
            <textarea
              rows={3}
              className="textarea"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        title="Delete Project"
        message={`Delete project "${deleteTarget?.name}" (${deleteTarget?.project_code})? Projects with active work orders cannot be deleted.`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
