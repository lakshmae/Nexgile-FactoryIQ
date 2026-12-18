import React, { useCallback, useEffect, useState } from 'react';
import { Award, CheckCircle2, ClipboardCheck, FileWarning, Plus, ShieldAlert } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { projectService } from '../../services/projectService';
import { productionService } from '../../services/productionService';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import { ErrorBanner } from '../../components/common/Loading';

export default function QualityDashboard() {
  const { user } = useAuth();
  const canLogInline = hasAnyRole(user, ['Quality Manager', 'Quality Engineer', 'Production Manager', 'Production Operator']);
  const canManageCompliance = hasAnyRole(user, ['Quality Manager', 'Quality Engineer']);

  const [tab, setTab] = useState('inspections');
  const [dash, setDash] = useState({});
  const [inspections, setInspections] = useState([]);
  const [defects, setDefects] = useState([]);
  const [ncrs, setNcrs] = useState([]);
  const [capas, setCapas] = useState([]);
  const [certs, setCerts] = useState([]);
  const [audits, setAudits] = useState([]);
  const [projects, setProjects] = useState([]);
  const [workOrders, setWorkOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalType, setModalType] = useState(null);
  const [form, setForm] = useState({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [dRes, iRes, defRes, nRes, cRes, certRes, aRes] = await Promise.all([
        api.get('/api/quality/dashboard'),
        api.get('/api/quality/inspections', { params: { page_size: 30 } }),
        api.get('/api/quality/defects', { params: { page_size: 30 } }),
        api.get('/api/quality/ncr', { params: { page_size: 30 } }),
        api.get('/api/quality/capa', { params: { page_size: 30 } }),
        api.get('/api/quality/certifications', { params: { page_size: 30 } }),
        api.get('/api/quality/audits', { params: { page_size: 30 } }),
      ]);
      setDash(dRes.data || {});
      setInspections(iRes.data?.items || []);
      setDefects(defRes.data?.items || []);
      setNcrs(nRes.data?.items || []);
      setCapas(cRes.data?.items || []);
      setCerts(certRes.data?.items || []);
      setAudits(aRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load quality records.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    Promise.all([
      projectService.list({ page_size: 100 }),
      productionService.listWorkOrders({ page_size: 100 }),
    ])
      .then(([p, w]) => {
        setProjects(p.items || []);
        setWorkOrders(w.items || []);
      })
      .catch(() => {});
  }, [loadAll]);

  const openModal = (type) => {
    const today = new Date().toISOString().slice(0, 10);
    if (type === 'inspection') {
      setForm({ project_id: projects[0]?.id || '', work_order_id: workOrders[0]?.id || '', inspection_type: 'In-Line', station: 'AOI Station', inspected_quantity: 50, passed_quantity: 49, failed_quantity: 1, result: 'Pass', inspection_date: today });
    } else if (type === 'defect') {
      setForm({ project_id: projects[0]?.id || '', work_order_id: workOrders[0]?.id || '', category: 'Solder Bridge', description: '', severity: 'Medium', station: 'SMT Line', date_reported: today, quantity_affected: 1 });
    } else if (type === 'ncr') {
      setForm({ project_id: projects[0]?.id || '', work_order_id: workOrders[0]?.id || '', title: '', defect_details: '', affected_product: '', affected_quantity: 2, containment_actions: '', severity: 'Major' });
    } else if (type === 'capa') {
      setForm({ ncr_id: ncrs[0]?.id || '', project_id: projects[0]?.id || '', title: '', root_cause_analysis: '', five_why_analysis: '', fishbone_analysis: '', corrective_actions: '', preventive_actions: '', due_date: today });
    } else if (type === 'certification') {
      setForm({ name: '', certification_number: '', category: 'ISO', issuing_organization: '', issue_date: today, expiry_date: today, renewal_status: 'Active' });
    } else if (type === 'audit') {
      setForm({ title: '', audit_type: 'Internal', project_id: projects[0]?.id || '', scheduled_date: today, checklist_summary: '', findings: '', status: 'Scheduled' });
    }
    setModalType(type);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const endpoints = {
        inspection: '/api/quality/inspections',
        defect: '/api/quality/defects',
        ncr: '/api/quality/ncr',
        capa: '/api/quality/capa',
        certification: '/api/quality/certifications',
        audit: '/api/quality/audits',
      };
      const payload = { ...form };
      ['project_id', 'work_order_id', 'ncr_id', 'inspected_quantity', 'passed_quantity', 'failed_quantity', 'quantity_affected', 'affected_quantity'].forEach((k) => {
        if (payload[k] === '') payload[k] = null;
        else if (payload[k] !== undefined && payload[k] !== null) payload[k] = Number(payload[k]);
      });
      await api.post(endpoints[modalType], payload);
      setModalType(null);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save record.'));
    }
  };

  const closeNcr = async (ncr) => {
    try {
      await api.put(`/api/quality/ncr/${ncr.id}`, { status: 'Closed' });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to close NCR.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Quality Management & Compliance"
        subtitle="Inspections, defect tracking, NCR containment, CAPA 5-Why/Fishbone, certifications, and audits"
        breadcrumbs={[{ label: 'Quality' }]}
        actions={
          <div className="actions-row">
            {canLogInline && (
              <>
                <Button variant="secondary" onClick={() => openModal('inspection')}><Plus size={14} /> Inspection</Button>
                <Button variant="secondary" onClick={() => openModal('defect')}><Plus size={14} /> Defect</Button>
              </>
            )}
            {canManageCompliance && (
              <>
                <Button onClick={() => openModal('ncr')}><Plus size={14} /> New NCR</Button>
                <Button variant="secondary" onClick={() => openModal('capa')}><Plus size={14} /> New CAPA</Button>
              </>
            )}
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="kpi-grid">
        <KpiCard label="Inspections" value={dash.total_inspections || 0} sub={`${dash.passed_inspections || 0} pass · ${dash.failed_inspections || 0} fail`} icon={ClipboardCheck} color="#2563eb" bg="#eff6ff" />
        <KpiCard label="Defect Rate" value={`${dash.defect_rate_pct || 0}%`} sub={`${dash.total_defects || 0} logged defects`} icon={ShieldAlert} color="#dc2626" bg="#fee2e2" />
        <KpiCard label="Open NCR / CAPA" value={`${dash.open_ncrs || 0} / ${dash.open_capas || 0}`} sub="Active containment & root cause" icon={FileWarning} color="#d97706" bg="#fef3c7" />
        <KpiCard label="Expiring Certs / Audits" value={`${dash.expiring_certifications || 0} / ${dash.open_audits || 0}`} sub="ISO, IATF, AS, IRIS, FDA" icon={Award} color="#16a34a" bg="#dcfce7" />
      </div>

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'inspections' ? 'active' : ''}`} onClick={() => setTab('inspections')}>Inspections ({inspections.length})</button>
        <button className={`tab-btn ${tab === 'defects' ? 'active' : ''}`} onClick={() => setTab('defects')}>Defects ({defects.length})</button>
        <button className={`tab-btn ${tab === 'ncr' ? 'active' : ''}`} onClick={() => setTab('ncr')}>NCR ({ncrs.length})</button>
        <button className={`tab-btn ${tab === 'capa' ? 'active' : ''}`} onClick={() => setTab('capa')}>CAPA ({capas.length})</button>
        <button className={`tab-btn ${tab === 'certs' ? 'active' : ''}`} onClick={() => setTab('certs')}>Certifications ({certs.length})</button>
        <button className={`tab-btn ${tab === 'audits' ? 'active' : ''}`} onClick={() => setTab('audits')}>Audits ({audits.length})</button>
      </div>

      {tab === 'inspections' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={inspections}
            columns={[
              { key: 'inspection_number', label: 'Inspection #', render: (r) => <strong>{r.inspection_number}</strong> },
              { key: 'inspection_type', label: 'Type' },
              { key: 'station', label: 'Station' },
              { key: 'work_order_number', label: 'Work Order' },
              { key: 'inspected_quantity', label: 'Inspected' },
              { key: 'passed_quantity', label: 'Passed' },
              { key: 'failed_quantity', label: 'Failed' },
              { key: 'inspection_date', label: 'Date' },
              { key: 'result', label: 'Result', render: (r) => <StatusBadge status={r.result} /> },
            ]}
          />
        </div>
      )}

      {tab === 'defects' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={defects}
            columns={[
              { key: 'defect_code', label: 'Defect ID', render: (r) => <strong>{r.defect_code}</strong> },
              { key: 'category', label: 'Category' },
              { key: 'description', label: 'Description' },
              { key: 'station', label: 'Station' },
              { key: 'work_order_number', label: 'Work Order' },
              { key: 'quantity_affected', label: 'Qty' },
              { key: 'severity', label: 'Severity', render: (r) => <StatusBadge status={r.severity} /> },
              { key: 'resolution_status', label: 'Status', render: (r) => <StatusBadge status={r.resolution_status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'ncr' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={ncrs}
            columns={[
              { key: 'ncr_number', label: 'NCR #', render: (r) => <strong>{r.ncr_number}</strong> },
              { key: 'title', label: 'Title' },
              { key: 'affected_product', label: 'Product' },
              { key: 'affected_quantity', label: 'Qty' },
              { key: 'containment_actions', label: 'Containment' },
              { key: 'severity', label: 'Severity', render: (r) => <StatusBadge status={r.severity} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Action',
                render: (r) =>
                  canManageCompliance && r.status !== 'Closed' ? (
                    <Button size="sm" variant="secondary" onClick={() => closeNcr(r)}>
                      <CheckCircle2 size={13} /> Close NCR
                    </Button>
                  ) : null,
              },
            ]}
          />
        </div>
      )}

      {tab === 'capa' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={capas}
            columns={[
              { key: 'capa_number', label: 'CAPA #', render: (r) => <strong>{r.capa_number}</strong> },
              { key: 'title', label: 'Title' },
              { key: 'root_cause_analysis', label: 'Root Cause' },
              { key: 'corrective_actions', label: 'Corrective Action' },
              { key: 'due_date', label: 'Due Date' },
              { key: 'verification_status', label: 'Verification', render: (r) => <StatusBadge status={r.verification_status} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'certs' && (
        <div className="card">
          {canManageCompliance && (
            <div className="card-header">
              <h3 className="card-title">Compliance Certifications</h3>
              <Button size="sm" onClick={() => openModal('certification')}><Plus size={14} /> Add Certification</Button>
            </div>
          )}
          <DataTable
            loading={loading}
            data={certs}
            columns={[
              { key: 'certification_number', label: 'Cert #', render: (r) => <strong>{r.certification_number}</strong> },
              { key: 'name', label: 'Certification' },
              { key: 'category', label: 'Standard' },
              { key: 'issuing_organization', label: 'Issuer' },
              { key: 'facility_name', label: 'Facility' },
              { key: 'expiry_date', label: 'Expiry Date' },
              { key: 'renewal_status', label: 'Status', render: (r) => <StatusBadge status={r.renewal_status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'audits' && (
        <div className="card">
          {canManageCompliance && (
            <div className="card-header">
              <h3 className="card-title">Quality & Compliance Audits</h3>
              <Button size="sm" onClick={() => openModal('audit')}><Plus size={14} /> Schedule Audit</Button>
            </div>
          )}
          <DataTable
            loading={loading}
            data={audits}
            columns={[
              { key: 'audit_number', label: 'Audit #', render: (r) => <strong>{r.audit_number}</strong> },
              { key: 'title', label: 'Title' },
              { key: 'audit_type', label: 'Type' },
              { key: 'facility_name', label: 'Facility' },
              { key: 'scheduled_date', label: 'Scheduled' },
              { key: 'score', label: 'Score', render: (r) => (r.score != null ? `${r.score}%` : '—') },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      <Modal
        isOpen={Boolean(modalType)}
        title={`Create ${modalType?.toUpperCase() || ''}`}
        onClose={() => setModalType(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setModalType(null)}>Cancel</Button>
            <Button type="submit" form="qa-modal-form">Save</Button>
          </>
        }
      >
        <form id="qa-modal-form" onSubmit={handleSubmit} className="form-grid">
          {modalType === 'inspection' && (
            <>
              <div className="form-field"><label className="form-label">Project</label><select className="select" value={form.project_id || ''} onChange={(e) => setForm({ ...form, project_id: e.target.value })} required>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></div>
              <div className="form-field"><label className="form-label">Type</label><select className="select" value={form.inspection_type || 'In-Line'} onChange={(e) => setForm({ ...form, inspection_type: e.target.value })}><option value="Incoming">Incoming</option><option value="In-Line">In-Line</option><option value="Final">Final</option><option value="OQC">OQC</option></select></div>
              <div className="form-field"><label className="form-label">Station</label><input className="input" value={form.station || ''} onChange={(e) => setForm({ ...form, station: e.target.value })} /></div>
              <div className="form-field"><label className="form-label">Result</label><select className="select" value={form.result || 'Pass'} onChange={(e) => setForm({ ...form, result: e.target.value })}><option value="Pass">Pass</option><option value="Fail">Fail</option><option value="Conditional">Conditional</option></select></div>
              <div className="form-field"><label className="form-label">Inspected Qty</label><input type="number" className="input" value={form.inspected_quantity || 0} onChange={(e) => setForm({ ...form, inspected_quantity: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Failed Qty</label><input type="number" className="input" value={form.failed_quantity || 0} onChange={(e) => setForm({ ...form, failed_quantity: e.target.value })} required /></div>
            </>
          )}
          {modalType === 'defect' && (
            <>
              <div className="form-field"><label className="form-label">Work Order</label><select className="select" value={form.work_order_id || ''} onChange={(e) => setForm({ ...form, work_order_id: e.target.value })} required>{workOrders.map((w) => <option key={w.id} value={w.id}>{w.work_order_number}</option>)}</select></div>
              <div className="form-field"><label className="form-label">Category</label><input className="input" value={form.category || ''} onChange={(e) => setForm({ ...form, category: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Severity</label><select className="select" value={form.severity || 'Medium'} onChange={(e) => setForm({ ...form, severity: e.target.value })}><option value="Low">Low</option><option value="Medium">Medium</option><option value="High">High</option><option value="Critical">Critical</option></select></div>
              <div className="form-field"><label className="form-label">Station</label><input className="input" value={form.station || ''} onChange={(e) => setForm({ ...form, station: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Description</label><textarea className="textarea" rows={3} value={form.description || ''} onChange={(e) => setForm({ ...form, description: e.target.value })} required /></div>
            </>
          )}
          {modalType === 'ncr' && (
            <>
              <div className="form-field full"><label className="form-label">NCR Title</label><input className="input" value={form.title || ''} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Affected Product</label><input className="input" value={form.affected_product || ''} onChange={(e) => setForm({ ...form, affected_product: e.target.value })} /></div>
              <div className="form-field"><label className="form-label">Affected Qty</label><input type="number" className="input" value={form.affected_quantity || 1} onChange={(e) => setForm({ ...form, affected_quantity: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Defect Details</label><textarea className="textarea" rows={2} value={form.defect_details || ''} onChange={(e) => setForm({ ...form, defect_details: e.target.value })} required /></div>
              <div className="form-field full"><label className="form-label">Containment Actions</label><textarea className="textarea" rows={2} value={form.containment_actions || ''} onChange={(e) => setForm({ ...form, containment_actions: e.target.value })} /></div>
            </>
          )}
          {modalType === 'capa' && (
            <>
              <div className="form-field full"><label className="form-label">CAPA Title</label><input className="input" value={form.title || ''} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></div>
              <div className="form-field full"><label className="form-label">5-Why Analysis</label><textarea className="textarea" rows={2} value={form.five_why_analysis || ''} onChange={(e) => setForm({ ...form, five_why_analysis: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Fishbone / Root Cause</label><textarea className="textarea" rows={2} value={form.root_cause_analysis || ''} onChange={(e) => setForm({ ...form, root_cause_analysis: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Corrective & Preventive Actions</label><textarea className="textarea" rows={2} value={form.corrective_actions || ''} onChange={(e) => setForm({ ...form, corrective_actions: e.target.value })} /></div>
            </>
          )}
          {modalType === 'certification' && (
            <>
              <div className="form-field"><label className="form-label">Certification Name</label><input className="input" value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Cert Number</label><input className="input" value={form.certification_number || ''} onChange={(e) => setForm({ ...form, certification_number: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Category</label><select className="select" value={form.category || 'ISO'} onChange={(e) => setForm({ ...form, category: e.target.value })}><option value="ISO">ISO</option><option value="IATF">IATF</option><option value="AS">AS</option><option value="EN">EN</option><option value="IRIS">IRIS</option><option value="NADCAP">NADCAP</option><option value="FDA">FDA</option></select></div>
              <div className="form-field"><label className="form-label">Issuing Org</label><input className="input" value={form.issuing_organization || ''} onChange={(e) => setForm({ ...form, issuing_organization: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Issue Date</label><input type="date" className="input" value={form.issue_date || ''} onChange={(e) => setForm({ ...form, issue_date: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Expiry Date</label><input type="date" className="input" value={form.expiry_date || ''} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} required /></div>
            </>
          )}
          {modalType === 'audit' && (
            <>
              <div className="form-field full"><label className="form-label">Audit Title</label><input className="input" value={form.title || ''} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Type</label><select className="select" value={form.audit_type || 'Internal'} onChange={(e) => setForm({ ...form, audit_type: e.target.value })}><option value="Internal">Internal</option><option value="External">External</option><option value="Customer">Customer</option><option value="Regulatory">Regulatory</option></select></div>
              <div className="form-field"><label className="form-label">Scheduled Date</label><input type="date" className="input" value={form.scheduled_date || ''} onChange={(e) => setForm({ ...form, scheduled_date: e.target.value })} required /></div>
              <div className="form-field full"><label className="form-label">Checklist Summary</label><textarea className="textarea" rows={2} value={form.checklist_summary || ''} onChange={(e) => setForm({ ...form, checklist_summary: e.target.value })} /></div>
            </>
          )}
        </form>
      </Modal>
    </div>
  );
}
