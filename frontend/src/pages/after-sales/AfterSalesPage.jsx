import React, { useCallback, useEffect, useState } from 'react';
import { Check, Package, Plus, RotateCcw, ShieldCheck, Wrench } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import { ErrorBanner } from '../../components/common/Loading';

export default function AfterSalesPage() {
  const { user } = useAuth();
  const isCustomer = user?.role?.name === 'Customer';
  const canSubmitRMA = hasAnyRole(user, ['Customer', 'Service Manager', 'Service Engineer']);
  const canManageService = hasAnyRole(user, ['Service Manager', 'Service Engineer']);

  const [tab, setTab] = useState('rma');
  const [dash, setDash] = useState({});
  const [rmas, setRmas] = useState([]);
  const [repairs, setRepairs] = useState([]);
  const [claims, setClaims] = useState([]);
  const [parts, setParts] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalType, setModalType] = useState(null);
  const [form, setForm] = useState({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [dRes, rRes, repRes, wRes, spRes] = await Promise.all([
        api.get('/api/after-sales/dashboard'),
        api.get('/api/rma', { params: { page_size: 40 } }),
        api.get('/api/repairs', { params: { page_size: 40 } }),
        api.get('/api/warranty', { params: { page_size: 40 } }),
        api.get('/api/spare-parts', { params: { page_size: 40 } }),
      ]);
      setDash(dRes.data || {});
      setRmas(rRes.data?.items || []);
      setRepairs(repRes.data?.items || []);
      setClaims(wRes.data?.items || []);
      setParts(spRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load after-sales data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    if (!isCustomer) {
      api.get('/api/customers', { params: { page_size: 100 } }).then((res) => setCustomers(res.data?.items || [])).catch(() => {});
    }
  }, [loadAll, isCustomer]);

  const openModal = (type) => {
    const today = new Date().toISOString().slice(0, 10);
    if (type === 'rma') {
      setForm({ customer_id: user?.customer_id || customers[0]?.id || '', product_name: '', serial_number: '', issue_reason: 'Hardware Fault', issue_description: '' });
    } else if (type === 'repair') {
      setForm({ rma_id: rmas[0]?.id || '', customer_id: rmas[0]?.customer_id || customers[0]?.id || '', product_name: rmas[0]?.product_name || '', serial_number: rmas[0]?.serial_number || '', diagnosis: '', quotation_amount: 350, status: 'Diagnosing' });
    } else if (type === 'warranty') {
      setForm({ customer_id: user?.customer_id || customers[0]?.id || '', product_name: '', serial_number: '', warranty_start_date: '2025-06-01', warranty_end_date: '2027-06-01', claim_date: today, issue_description: '', claim_amount: 450 });
    } else if (type === 'part') {
      setForm({ part_number: `SP-${Math.floor(100 + Math.random() * 899)}`, name: '', category: 'Electronics', compatible_products: '', stock_quantity: 25, minimum_stock: 10, unit_price: 120 });
    }
    setModalType(type);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      if (modalType === 'rma') {
        await api.post('/api/rma', { ...form, customer_id: form.customer_id ? Number(form.customer_id) : null });
      } else if (modalType === 'repair') {
        await api.post('/api/repairs', {
          ...form,
          rma_id: form.rma_id ? Number(form.rma_id) : null,
          customer_id: form.customer_id ? Number(form.customer_id) : null,
          quotation_amount: Number(form.quotation_amount),
        });
      } else if (modalType === 'warranty') {
        await api.post('/api/warranty', {
          ...form,
          customer_id: form.customer_id ? Number(form.customer_id) : null,
          claim_amount: Number(form.claim_amount),
        });
      } else if (modalType === 'part') {
        await api.post('/api/spare-parts', {
          ...form,
          stock_quantity: Number(form.stock_quantity),
          minimum_stock: Number(form.minimum_stock),
          unit_price: Number(form.unit_price),
        });
      }
      setModalType(null);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save after-sales record.'));
    }
  };

  const updateRmaStatus = async (rma, status) => {
    try {
      await api.put(`/api/rma/${rma.id}`, { status });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update RMA.'));
    }
  };

  const updateClaimStatus = async (claim, status) => {
    try {
      await api.put(`/api/warranty/${claim.id}`, { status });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update warranty claim.'));
    }
  };

  const orderSparePart = async (part) => {
    try {
      await api.post('/api/spare-part-orders', { spare_part_id: part.id, quantity: 1 });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to order spare part.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="After-Sales Service, RMA & Warranty"
        subtitle="Manage customer RMA returns, depot repair quotations, warranty claims, and spare parts"
        breadcrumbs={[{ label: 'After-Sales' }]}
        actions={
          <div className="actions-row">
            {canSubmitRMA && <Button onClick={() => openModal('rma')}><Plus size={14} /> Submit RMA</Button>}
            {canSubmitRMA && <Button variant="secondary" onClick={() => openModal('warranty')}><Plus size={14} /> Warranty Claim</Button>}
            {canManageService && <Button variant="secondary" onClick={() => openModal('repair')}><Plus size={14} /> Repair Case</Button>}
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="kpi-grid">
        <KpiCard label="RMA Requests" value={dash.total_rma_requests || 0} sub={`${dash.pending_rma_requests || 0} pending review`} icon={RotateCcw} color="#2563eb" bg="#eff6ff" />
        <KpiCard label="Repair Cases" value={dash.open_repair_cases || 0} sub={`${dash.completed_repairs || 0} completed`} icon={Wrench} color="#d97706" bg="#fef3c7" />
        <KpiCard label="Warranty Claims" value={dash.active_warranty_claims || 0} sub={`${dash.approved_warranty_claims || 0} approved`} icon={ShieldCheck} color="#16a34a" bg="#dcfce7" />
        <KpiCard label="Spare Parts Available" value={`${dash.spare_parts_available || 0} / ${dash.spare_parts_total || 0}`} sub="In depot stock" icon={Package} color="#0284c7" bg="#e0f2fe" />
      </div>

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'rma' ? 'active' : ''}`} onClick={() => setTab('rma')}>RMA Requests ({rmas.length})</button>
        <button className={`tab-btn ${tab === 'repairs' ? 'active' : ''}`} onClick={() => setTab('repairs')}>Repair Cases ({repairs.length})</button>
        <button className={`tab-btn ${tab === 'warranty' ? 'active' : ''}`} onClick={() => setTab('warranty')}>Warranty Claims ({claims.length})</button>
        <button className={`tab-btn ${tab === 'parts' ? 'active' : ''}`} onClick={() => setTab('parts')}>Spare Parts ({parts.length})</button>
      </div>

      {tab === 'rma' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={rmas}
            columns={[
              { key: 'rma_number', label: 'RMA #', render: (r) => <strong>{r.rma_number}</strong> },
              { key: 'customer_name', label: 'Customer' },
              { key: 'product_name', label: 'Product' },
              { key: 'serial_number', label: 'Serial #' },
              { key: 'issue_reason', label: 'Reason' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Actions',
                render: (r) =>
                  canManageService && ['Submitted', 'Under Review'].includes(r.status) ? (
                    <div className="actions-row">
                      <Button size="sm" variant="success" onClick={() => updateRmaStatus(r, 'Approved')}><Check size={12} /> Approve</Button>
                      <Button size="sm" variant="secondary" onClick={() => updateRmaStatus(r, 'Rejected')}>Reject</Button>
                    </div>
                  ) : null,
              },
            ]}
          />
        </div>
      )}

      {tab === 'repairs' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={repairs}
            columns={[
              { key: 'case_number', label: 'Case #', render: (r) => <strong>{r.case_number}</strong> },
              { key: 'rma_number', label: 'RMA #' },
              { key: 'product_name', label: 'Product' },
              { key: 'diagnosis', label: 'Diagnosis' },
              { key: 'quotation_amount', label: 'Quote', render: (r) => `$${r.quotation_amount}` },
              { key: 'customer_approval_status', label: 'Cust Approval', render: (r) => <StatusBadge status={r.customer_approval_status} /> },
              { key: 'final_test_result', label: 'Final Test', render: (r) => <StatusBadge status={r.final_test_result} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'warranty' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={claims}
            columns={[
              { key: 'claim_number', label: 'Claim #', render: (r) => <strong>{r.claim_number}</strong> },
              { key: 'customer_name', label: 'Customer' },
              { key: 'product_name', label: 'Product' },
              { key: 'serial_number', label: 'Serial #' },
              { key: 'is_within_warranty', label: 'Validity', render: (r) => <StatusBadge status={r.is_within_warranty ? 'Active' : 'Expired'} /> },
              { key: 'claim_amount', label: 'Amount', render: (r) => `$${r.claim_amount}` },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Actions',
                render: (r) =>
                  hasAnyRole(user, ['Service Manager']) && r.status === 'Submitted' ? (
                    <Button size="sm" variant="success" onClick={() => updateClaimStatus(r, 'Approved')}>Approve</Button>
                  ) : null,
              },
            ]}
          />
        </div>
      )}

      {tab === 'parts' && (
        <div className="card">
          {canManageService && (
            <div className="card-header">
              <h3 className="card-title">Spare Parts Catalog</h3>
              <Button size="sm" onClick={() => openModal('part')}><Plus size={14} /> Add Spare Part</Button>
            </div>
          )}
          <DataTable
            loading={loading}
            data={parts}
            columns={[
              { key: 'part_number', label: 'Part #', render: (r) => <strong>{r.part_number}</strong> },
              { key: 'name', label: 'Part Name' },
              { key: 'category', label: 'Category' },
              { key: 'compatible_products', label: 'Compatible Products' },
              { key: 'stock_quantity', label: 'Stock' },
              { key: 'unit_price', label: 'Unit Price', render: (r) => `$${r.unit_price}` },
              {
                key: 'actions',
                label: 'Order',
                render: (r) => (
                  <Button size="sm" variant="secondary" disabled={r.stock_quantity < 1} onClick={() => orderSparePart(r)}>
                    Order 1
                  </Button>
                ),
              },
            ]}
          />
        </div>
      )}

      <Modal isOpen={Boolean(modalType)} title={`Create ${modalType?.toUpperCase() || ''}`} onClose={() => setModalType(null)} footer={<><Button variant="secondary" onClick={() => setModalType(null)}>Cancel</Button><Button type="submit" form="as-form">Submit</Button></>}>
        <form id="as-form" onSubmit={handleCreate} className="form-grid">
          {modalType === 'rma' && (
            <>
              {!isCustomer && (
                <div className="form-field full"><label className="form-label">Customer</label><select className="select" value={form.customer_id || ''} onChange={(e) => setForm({ ...form, customer_id: e.target.value })} required>{customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
              )}
              <div className="form-field"><label className="form-label">Product Name</label><input className="input" value={form.product_name || ''} onChange={(e) => setForm({ ...form, product_name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Serial Number</label><input className="input" value={form.serial_number || ''} onChange={(e) => setForm({ ...form, serial_number: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Issue Reason</label><input className="input" value={form.issue_reason || ''} onChange={(e) => setForm({ ...form, issue_reason: e.target.value })} required /></div>
              <div className="form-field full"><label className="form-label">Issue Description</label><textarea className="textarea" rows={3} value={form.issue_description || ''} onChange={(e) => setForm({ ...form, issue_description: e.target.value })} required /></div>
            </>
          )}
          {modalType === 'repair' && (
            <>
              <div className="form-field"><label className="form-label">Product Name</label><input className="input" value={form.product_name || ''} onChange={(e) => setForm({ ...form, product_name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Quotation ($)</label><input type="number" className="input" value={form.quotation_amount || 0} onChange={(e) => setForm({ ...form, quotation_amount: e.target.value })} /></div>
              <div className="form-field full"><label className="form-label">Diagnosis</label><textarea className="textarea" rows={3} value={form.diagnosis || ''} onChange={(e) => setForm({ ...form, diagnosis: e.target.value })} /></div>
            </>
          )}
          {modalType === 'warranty' && (
            <>
              {!isCustomer && (
                <div className="form-field full"><label className="form-label">Customer</label><select className="select" value={form.customer_id || ''} onChange={(e) => setForm({ ...form, customer_id: e.target.value })} required>{customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
              )}
              <div className="form-field"><label className="form-label">Product Name</label><input className="input" value={form.product_name || ''} onChange={(e) => setForm({ ...form, product_name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Serial Number</label><input className="input" value={form.serial_number || ''} onChange={(e) => setForm({ ...form, serial_number: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Warranty Start</label><input type="date" className="input" value={form.warranty_start_date || ''} onChange={(e) => setForm({ ...form, warranty_start_date: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Warranty End</label><input type="date" className="input" value={form.warranty_end_date || ''} onChange={(e) => setForm({ ...form, warranty_end_date: e.target.value })} required /></div>
              <div className="form-field full"><label className="form-label">Issue Description</label><textarea className="textarea" rows={2} value={form.issue_description || ''} onChange={(e) => setForm({ ...form, issue_description: e.target.value })} required /></div>
            </>
          )}
          {modalType === 'part' && (
            <>
              <div className="form-field"><label className="form-label">Part #</label><input className="input" value={form.part_number || ''} onChange={(e) => setForm({ ...form, part_number: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Name</label><input className="input" value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Stock Qty</label><input type="number" className="input" value={form.stock_quantity || 0} onChange={(e) => setForm({ ...form, stock_quantity: e.target.value })} required /></div>
              <div className="form-field"><label className="form-label">Unit Price ($)</label><input type="number" className="input" value={form.unit_price || 0} onChange={(e) => setForm({ ...form, unit_price: e.target.value })} required /></div>
            </>
          )}
        </form>
      </Modal>
    </div>
  );
}
