import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, Check, Download, Eye, FileUp, X } from 'lucide-react';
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

const CATEGORIES = [
  'BOM', 'Engineering Drawings', 'Technical Specifications', 'Quality Reports',
  'Inspection Reports', 'Certificates', 'Audit Documents', 'Test Results',
  'Production Reports', 'Customer Documents',
];

export default function DocumentLibrary() {
  const { user } = useAuth();
  const isCustomer = user?.role?.name === 'Customer';
  const canUpload = !isCustomer;
  const canApprove = hasAnyRole(user, ['Engineering Manager', 'Project Manager', 'Quality Manager']);

  const [tab, setTab] = useState('documents');
  const [docs, setDocs] = useState({ items: [], total: 0, total_pages: 1 });
  const [articles, setArticles] = useState([]);
  const [projects, setProjects] = useState([]);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [uploadModal, setUploadModal] = useState(false);
  const [uploadForm, setUploadForm] = useState({ title: '', category: 'BOM', project_id: '', version_number: '1.0', eco_number: '', status_value: 'Pending Approval', description: '' });
  const [fileObj, setFileObj] = useState(null);

  const [detailDoc, setDetailDoc] = useState(null);
  const [kbModal, setKbModal] = useState(false);
  const [kbForm, setKbForm] = useState({ title: '', category: 'Manufacturing Procedure', content: '', tags: '' });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [dRes, kRes] = await Promise.all([
        api.get('/api/documents', { params: { page, page_size: 15, search: search || undefined, category: category || undefined } }),
        api.get('/api/knowledge', { params: { page_size: 30, search: search || undefined } }),
      ]);
      setDocs(dRes.data);
      setArticles(kRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load documents & knowledge base.'));
    } finally {
      setLoading(false);
    }
  }, [page, search, category]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    projectService.list({ page_size: 100 }).then((res) => setProjects(res.items || [])).catch(() => {});
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!fileObj) return setError('Please select a file to upload.');
    try {
      const fd = new FormData();
      fd.append('title', uploadForm.title);
      fd.append('category', uploadForm.category);
      if (uploadForm.project_id) fd.append('project_id', uploadForm.project_id);
      fd.append('version_number', uploadForm.version_number);
      if (uploadForm.eco_number) fd.append('eco_number', uploadForm.eco_number);
      fd.append('status_value', uploadForm.status_value);
      if (uploadForm.description) fd.append('description', uploadForm.description);
      fd.append('file', fileObj);
      await api.post('/api/documents/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      setUploadModal(false);
      setFileObj(null);
      loadData();
    } catch (err) {
      setError(getErrorMessage(err, 'File upload failed.'));
    }
  };

  const handleDownload = async (doc, preview = false) => {
    try {
      const res = await api.get(`/api/documents/${doc.id}/download`, {
        params: { preview },
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(res.data);
      if (preview) {
        window.open(url, '_blank', 'noopener,noreferrer');
      } else {
        const a = document.createElement('a');
        a.href = url;
        a.download = doc.file_name;
        a.click();
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to download document.'));
    }
  };

  const handleApproval = async (doc, decision) => {
    try {
      await api.post(`/api/documents/${doc.id}/approve`, {
        decision,
        comments: `${decision} via Document Control Portal`,
      });
      setDetailDoc(null);
      loadData();
    } catch (err) {
      setError(getErrorMessage(err, 'Approval action failed.'));
    }
  };

  const handleCreateKB = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/knowledge', kbForm);
      setKbModal(false);
      setKbForm({ title: '', category: 'Manufacturing Procedure', content: '', tags: '' });
      loadData();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to publish article.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Documents, Revisions & Knowledge Base"
        subtitle="Controlled BOMs, drawings, ECO revisions, approval workflows, and manufacturing SOPs"
        breadcrumbs={[{ label: 'Documents' }]}
        actions={
          canUpload && (
            <div className="actions-row">
              <Button variant="secondary" onClick={() => setKbModal(true)}><BookOpen size={14} /> New KB Article</Button>
              <Button onClick={() => setUploadModal(true)}><FileUp size={15} /> Upload Document</Button>
            </div>
          )
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'documents' ? 'active' : ''}`} onClick={() => setTab('documents')}>Controlled Documents ({docs.total})</button>
        <button className={`tab-btn ${tab === 'knowledge' ? 'active' : ''}`} onClick={() => setTab('knowledge')}>Knowledge Base & SOPs ({articles.length})</button>
      </div>

      {tab === 'documents' && (
        <div className="card">
          <div className="filter-bar">
            <SearchBar value={search} onChange={(v) => { setPage(1); setSearch(v); }} placeholder="Search document code, title, or ECO..." />
            <select className="select" style={{ width: 220 }} value={category} onChange={(e) => { setPage(1); setCategory(e.target.value); }}>
              <option value="">All Categories</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <DataTable
            loading={loading}
            data={docs.items}
            page={page}
            totalPages={docs.total_pages}
            total={docs.total}
            onPageChange={setPage}
            columns={[
              { key: 'document_code', label: 'Code', render: (r) => <strong>{r.document_code}</strong> },
              { key: 'title', label: 'Title' },
              { key: 'category', label: 'Category' },
              { key: 'project_name', label: 'Project' },
              { key: 'current_version', label: 'Rev', render: (r) => `v${r.current_version}` },
              { key: 'eco_number', label: 'ECO #' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Actions',
                render: (r) => (
                  <div className="actions-row">
                    <Button size="sm" variant="secondary" onClick={() => setDetailDoc(r)}><Eye size={13} /> Details</Button>
                    <Button size="sm" variant="secondary" onClick={() => handleDownload(r, false)}><Download size={13} /></Button>
                  </div>
                ),
              },
            ]}
          />
        </div>
      )}

      {tab === 'knowledge' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 16 }}>
          {articles.length === 0 ? (
            <div className="card empty-state">No knowledge articles found.</div>
          ) : (
            articles.map((a) => (
              <div key={a.id} className="card" style={{ marginBottom: 0 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                  <span className="badge badge-blue">{a.category}</span>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>By {a.author_name}</span>
                </div>
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>{a.title}</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>{a.content}</p>
                {a.tags && <div style={{ marginTop: 10, fontSize: 12, color: 'var(--primary)' }}>Tags: {a.tags}</div>}
              </div>
            ))
          )}
        </div>
      )}

      <Modal isOpen={uploadModal} title="Upload Controlled Document" onClose={() => setUploadModal(false)} footer={<><Button variant="secondary" onClick={() => setUploadModal(false)}>Cancel</Button><Button type="submit" form="doc-up-form">Upload</Button></>}>
        <form id="doc-up-form" onSubmit={handleUpload} className="form-grid">
          <div className="form-field full"><label className="form-label">Document Title</label><input className="input" value={uploadForm.title} onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Category</label><select className="select" value={uploadForm.category} onChange={(e) => setUploadForm({ ...uploadForm, category: e.target.value })}>{CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}</select></div>
          <div className="form-field"><label className="form-label">Project</label><select className="select" value={uploadForm.project_id} onChange={(e) => setUploadForm({ ...uploadForm, project_id: e.target.value })}><option value="">General / Unlinked</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.project_code} - {p.name}</option>)}</select></div>
          <div className="form-field"><label className="form-label">Version</label><input className="input" value={uploadForm.version_number} onChange={(e) => setUploadForm({ ...uploadForm, version_number: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">ECO Number</label><input className="input" value={uploadForm.eco_number} onChange={(e) => setUploadForm({ ...uploadForm, eco_number: e.target.value })} placeholder="ECO-2026-XXX" /></div>
          <div className="form-field full"><label className="form-label">File</label><input type="file" className="input" onChange={(e) => setFileObj(e.target.files?.[0] || null)} required /></div>
          <div className="form-field full"><label className="form-label">Description</label><textarea className="textarea" rows={2} value={uploadForm.description} onChange={(e) => setUploadForm({ ...uploadForm, description: e.target.value })} /></div>
        </form>
      </Modal>

      <Modal
        isOpen={Boolean(detailDoc)}
        title={detailDoc ? `${detailDoc.document_code}: ${detailDoc.title}` : ''}
        onClose={() => setDetailDoc(null)}
        footer={
          detailDoc && (
            <>
              <Button variant="secondary" onClick={() => handleDownload(detailDoc, true)}>Preview</Button>
              <Button variant="secondary" onClick={() => handleDownload(detailDoc, false)}><Download size={14} /> Download</Button>
              {canApprove && detailDoc.status !== 'Approved' && (
                <>
                  <Button variant="danger" onClick={() => handleApproval(detailDoc, 'Rejected')}><X size={14} /> Reject</Button>
                  <Button variant="success" onClick={() => handleApproval(detailDoc, 'Approved')}><Check size={14} /> Approve</Button>
                </>
              )}
            </>
          )
        }
      >
        {detailDoc && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
              <StatusBadge status={detailDoc.status} />
              <span className="badge badge-gray">{detailDoc.category}</span>
              <span className="badge badge-blue">v{detailDoc.current_version}</span>
              {detailDoc.eco_number && <span className="badge badge-yellow">{detailDoc.eco_number}</span>}
            </div>
            <p style={{ color: 'var(--text-secondary)' }}>{detailDoc.description || 'No description provided.'}</p>
            <div>
              <strong>Revision History ({detailDoc.versions?.length || 0})</strong>
              <ul style={{ marginTop: 6, paddingLeft: 18, fontSize: 13 }}>
                {(detailDoc.versions || []).map((v) => (
                  <li key={v.id}>v{v.version_number} — {v.file_name} ({v.change_summary || 'Uploaded'})</li>
                ))}
              </ul>
            </div>
            <div>
              <strong>Approval History ({detailDoc.approvals?.length || 0})</strong>
              <ul style={{ marginTop: 6, paddingLeft: 18, fontSize: 13 }}>
                {(detailDoc.approvals || []).map((a) => (
                  <li key={a.id}>{a.decision} by {a.approver_name} — {a.comments}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </Modal>

      <Modal isOpen={kbModal} title="Publish Knowledge Base Article" onClose={() => setKbModal(false)} footer={<><Button variant="secondary" onClick={() => setKbModal(false)}>Cancel</Button><Button type="submit" form="kb-form">Publish</Button></>}>
        <form id="kb-form" onSubmit={handleCreateKB} className="form-grid">
          <div className="form-field full"><label className="form-label">Title</label><input className="input" value={kbForm.title} onChange={(e) => setKbForm({ ...kbForm, title: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Category</label><select className="select" value={kbForm.category} onChange={(e) => setKbForm({ ...kbForm, category: e.target.value })}><option value="Manufacturing Procedure">Manufacturing Procedure</option><option value="Quality Standard">Quality Standard</option><option value="Training">Training</option><option value="FAQ">FAQ</option></select></div>
          <div className="form-field"><label className="form-label">Tags</label><input className="input" value={kbForm.tags} onChange={(e) => setKbForm({ ...kbForm, tags: e.target.value })} placeholder="SMT,SOP,quality" /></div>
          <div className="form-field full"><label className="form-label">Content</label><textarea className="textarea" rows={5} value={kbForm.content} onChange={(e) => setKbForm({ ...kbForm, content: e.target.value })} required /></div>
        </form>
      </Modal>
    </div>
  );
}
