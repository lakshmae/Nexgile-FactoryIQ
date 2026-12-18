import React, { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Check, MessageSquare, Plus, Send } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { projectService } from '../../services/projectService';
import { productionService } from '../../services/productionService';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import Loading, { ErrorBanner } from '../../components/common/Loading';

export default function ProjectDetails() {
  const { id } = useParams();
  const { user } = useAuth();
  const canManage = hasAnyRole(user, ['Project Manager', 'Engineering Manager']);

  const [project, setProject] = useState(null);
  const [milestones, setMilestones] = useState([]);
  const [workOrders, setWorkOrders] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [comments, setComments] = useState([]);
  const [tab, setTab] = useState('milestones');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [msModal, setMsModal] = useState(false);
  const [msForm, setMsForm] = useState({ title: '', description: '', planned_date: '', status: 'Pending' });
  const [commentText, setCommentText] = useState('');
  const [mentionsText, setMentionsText] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [p, ms, wo, docs, cmts] = await Promise.all([
        projectService.get(id),
        projectService.listMilestones(id),
        productionService.listWorkOrders({ project_id: id, page_size: 50 }),
        api.get('/api/documents', { params: { project_id: id, page_size: 50 } }),
        api.get('/api/comments', { params: { project_id: id } }),
      ]);
      setProject(p);
      setMilestones(ms || []);
      setWorkOrders(wo.items || []);
      setDocuments(docs.data?.items || []);
      setComments(cmts.data || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load project details.'));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAddMilestone = async (e) => {
    e.preventDefault();
    try {
      await projectService.createMilestone({ ...msForm, project_id: Number(id) });
      setMsModal(false);
      setMsForm({ title: '', description: '', planned_date: '', status: 'Pending' });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create milestone.'));
    }
  };

  const markMilestoneDone = async (m) => {
    try {
      await projectService.updateMilestone(m.id, {
        status: 'Completed',
        actual_date: new Date().toISOString().slice(0, 10),
      });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update milestone.'));
    }
  };

  const handlePostComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    try {
      await api.post('/api/comments', {
        project_id: Number(id),
        entity_type: 'project',
        entity_id: Number(id),
        content: commentText.trim(),
        mentions: mentionsText.trim() || null,
      });
      setCommentText('');
      setMentionsText('');
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to post comment.'));
    }
  };

  if (loading) return <Loading text="Loading project workspace..." />;
  if (!project) return <ErrorBanner message={error || 'Project not found.'} />;

  return (
    <div>
      <PageHeader
        title={`${project.project_code}: ${project.name}`}
        subtitle={`${project.customer_name || ''} · ${project.facility_name || 'Unassigned site'} · Stage: ${project.stage}`}
        breadcrumbs={[{ label: 'Projects', to: '/projects' }, { label: project.project_code }]}
        actions={<StatusBadge status={project.status} />}
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="card" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 16 }}>
        <div><div className="kpi-label">Project Manager</div><div style={{ fontWeight: 600, marginTop: 4 }}>{project.project_manager_name || 'Unassigned'}</div></div>
        <div><div className="kpi-label">Priority</div><div style={{ marginTop: 4 }}><StatusBadge status={project.priority} /></div></div>
        <div><div className="kpi-label">Start / Expected End</div><div style={{ fontWeight: 600, marginTop: 4 }}>{project.start_date || '—'} → {project.expected_end_date || '—'}</div></div>
        <div>
          <div className="kpi-label">Overall Progress</div>
          <div style={{ fontWeight: 700, marginTop: 4 }}>{project.progress_percentage}%</div>
          <div className="progress-track" style={{ marginTop: 5 }}><div className="progress-fill" style={{ width: `${project.progress_percentage}%` }} /></div>
        </div>
      </div>

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'milestones' ? 'active' : ''}`} onClick={() => setTab('milestones')}>
          Milestones ({milestones.length})
        </button>
        <button className={`tab-btn ${tab === 'workorders' ? 'active' : ''}`} onClick={() => setTab('workorders')}>
          Work Orders ({workOrders.length})
        </button>
        <button className={`tab-btn ${tab === 'documents' ? 'active' : ''}`} onClick={() => setTab('documents')}>
          Engineering Docs ({documents.length})
        </button>
        <button className={`tab-btn ${tab === 'discussion' ? 'active' : ''}`} onClick={() => setTab('discussion')}>
          Collaboration Thread ({comments.length})
        </button>
      </div>

      {tab === 'milestones' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Project Milestones</h3>
            {canManage && (
              <Button size="sm" onClick={() => setMsModal(true)}>
                <Plus size={14} /> Add Milestone
              </Button>
            )}
          </div>
          {milestones.length === 0 ? (
            <div className="empty-state">No milestones defined for this project.</div>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr><th>Title</th><th>Owner</th><th>Planned Date</th><th>Actual Date</th><th>Status</th><th>Action</th></tr>
                </thead>
                <tbody>
                  {milestones.map((m) => (
                    <tr key={m.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{m.title}</div>
                        <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{m.description}</div>
                      </td>
                      <td>{m.owner_name || '—'}</td>
                      <td>{m.planned_date}</td>
                      <td>{m.actual_date || '—'}</td>
                      <td><StatusBadge status={m.is_overdue ? 'Overdue' : m.status} /></td>
                      <td>
                        {canManage && m.status !== 'Completed' && (
                          <Button size="sm" variant="secondary" onClick={() => markMilestoneDone(m)}>
                            <Check size={13} /> Complete
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'workorders' && (
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Linked Work Orders</h3>
          {workOrders.length === 0 ? (
            <div className="empty-state">No work orders generated for this project.</div>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>WO #</th><th>Product</th><th>Line</th><th>Stage</th><th>Progress</th><th>Status</th></tr></thead>
                <tbody>
                  {workOrders.map((w) => (
                    <tr key={w.id}>
                      <td><strong>{w.work_order_number}</strong></td>
                      <td>{w.product_name}</td>
                      <td>{w.line_name || '—'}</td>
                      <td>{w.stage}</td>
                      <td>{w.completed_quantity} / {w.target_quantity} ({w.progress_pct}%)</td>
                      <td><StatusBadge status={w.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'documents' && (
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Engineering & Controlled Documents</h3>
          {documents.length === 0 ? (
            <div className="empty-state">No documents linked to this project.</div>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Doc Code</th><th>Title</th><th>Category</th><th>Rev</th><th>ECO #</th><th>Status</th></tr></thead>
                <tbody>
                  {documents.map((d) => (
                    <tr key={d.id}>
                      <td><strong>{d.document_code}</strong></td>
                      <td>{d.title}</td>
                      <td>{d.category}</td>
                      <td>v{d.current_version}</td>
                      <td>{d.eco_number || '—'}</td>
                      <td><StatusBadge status={d.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'discussion' && (
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
            <MessageSquare size={17} /> Project Communication Thread
          </h3>
          <form onSubmit={handlePostComment} style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 20 }}>
            <textarea
              className="textarea"
              rows={2}
              placeholder="Write a project update, engineering note, or question..."
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
            />
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              <input
                className="input"
                style={{ maxWidth: 260 }}
                placeholder="Mention users (e.g. @Jordan, @Maya)"
                value={mentionsText}
                onChange={(e) => setMentionsText(e.target.value)}
              />
              <Button type="submit" size="sm">
                <Send size={14} /> Post Message
              </Button>
            </div>
          </form>

          {comments.length === 0 ? (
            <div className="empty-state">No discussion messages yet.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {comments.map((c) => (
                <div key={c.id} style={{ padding: 14, background: '#f8fafc', borderRadius: 8, border: '1px solid var(--border-color)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <strong>{c.author_name} <span className="badge badge-gray" style={{ marginLeft: 6 }}>{c.author_role}</span></strong>
                    <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(c.created_at).toLocaleString()}</span>
                  </div>
                  <p style={{ color: 'var(--text-primary)' }}>{c.content}</p>
                  {c.mentions && <div style={{ fontSize: 12, color: 'var(--primary)', marginTop: 4 }}>Mentions: {c.mentions}</div>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <Modal
        isOpen={msModal}
        title="Add Project Milestone"
        onClose={() => setMsModal(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setMsModal(false)}>Cancel</Button>
            <Button type="submit" form="ms-form">Save Milestone</Button>
          </>
        }
      >
        <form id="ms-form" onSubmit={handleAddMilestone} className="form-grid">
          <div className="form-field full">
            <label className="form-label">Milestone Title</label>
            <input className="input" value={msForm.title} onChange={(e) => setMsForm({ ...msForm, title: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Planned Date</label>
            <input type="date" className="input" value={msForm.planned_date} onChange={(e) => setMsForm({ ...msForm, planned_date: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Status</label>
            <select className="select" value={msForm.status} onChange={(e) => setMsForm({ ...msForm, status: e.target.value })}>
              <option value="Pending">Pending</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
              <option value="Overdue">Overdue</option>
            </select>
          </div>
          <div className="form-field full">
            <label className="form-label">Description</label>
            <textarea className="textarea" rows={2} value={msForm.description} onChange={(e) => setMsForm({ ...msForm, description: e.target.value })} />
          </div>
        </form>
      </Modal>
    </div>
  );
}
