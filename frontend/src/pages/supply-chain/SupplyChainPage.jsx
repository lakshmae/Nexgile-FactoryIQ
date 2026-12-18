import React, { useCallback, useEffect, useState } from 'react';
import { Building2, Check, PackageCheck, Plus, ShoppingCart, TrendingDown } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import SearchBar from '../../components/common/SearchBar';
import { ErrorBanner } from '../../components/common/Loading';

export default function SupplyChainPage() {
  const { user } = useAuth();
  const canWrite = hasAnyRole(user, ['Supply Chain Manager']);

  const [tab, setTab] = useState('pos');
  const [dash, setDash] = useState({});
  const [suppliers, setSuppliers] = useState([]);
  const [pos, setPos] = useState([]);
  const [invItems, setInvItems] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [supModal, setSupModal] = useState(false);
  const [supForm, setSupForm] = useState({ supplier_code: '', name: '', contact_name: '', contact_email: '', country: '', category: '', lead_time_days: 14 });
  const [poModal, setPoModal] = useState(false);
  const [poForm, setPoForm] = useState({ supplier_id: '', order_date: new Date().toISOString().slice(0, 10), expected_delivery_date: '', inventory_item_id: '', quantity: 100, unit_price: 25, status: 'Pending' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [dRes, sRes, poRes, iRes] = await Promise.all([
        api.get('/api/inventory/dashboard'),
        api.get('/api/suppliers', { params: { page_size: 50, search: search || undefined } }),
        api.get('/api/purchase-orders', { params: { page_size: 50, search: search || undefined } }),
        api.get('/api/inventory', { params: { page_size: 100 } }),
      ]);
      setDash(dRes.data || {});
      setSuppliers(sRes.data?.items || []);
      setPos(poRes.data?.items || []);
      setInvItems(iRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load supply chain data.'));
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateSupplier = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/suppliers', { ...supForm, lead_time_days: Number(supForm.lead_time_days) });
      setSupModal(false);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create supplier.'));
    }
  };

  const handleCreatePO = async (e) => {
    e.preventDefault();
    try {
      const selectedItem = invItems.find((i) => i.id === Number(poForm.inventory_item_id));
      await api.post('/api/purchase-orders', {
        supplier_id: Number(poForm.supplier_id),
        order_date: poForm.order_date,
        expected_delivery_date: poForm.expected_delivery_date || null,
        status: poForm.status,
        items: [
          {
            inventory_item_id: selectedItem ? selectedItem.id : null,
            material_name: selectedItem ? selectedItem.name : 'Production Material',
            sku: selectedItem ? selectedItem.sku : null,
            quantity: Number(poForm.quantity),
            unit_price: Number(poForm.unit_price),
          },
        ],
      });
      setPoModal(false);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create purchase order.'));
    }
  };

  const approvePO = async (po) => {
    try {
      await api.put(`/api/purchase-orders/${po.id}`, { status: 'Approved' });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to approve purchase order.'));
    }
  };

  const receivePO = async (po) => {
    try {
      const itemsToReceive = (po.items || [])
        .filter((i) => i.quantity > i.received_quantity)
        .map((i) => ({ item_id: i.id, received_quantity: i.quantity - i.received_quantity }));
      if (itemsToReceive.length === 0) return;
      await api.post(`/api/purchase-orders/${po.id}/receive`, { items: itemsToReceive });
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to receive PO items.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Supply Chain & Procurement"
        subtitle="Manage qualified suppliers, purchase orders, receipts, and procurement SLAs"
        breadcrumbs={[{ label: 'Supply Chain' }]}
        actions={
          canWrite && (
            <div className="actions-row">
              <Button variant="secondary" onClick={() => { setSupForm({ supplier_code: `SUP-${Math.floor(100 + Math.random() * 899)}`, name: '', contact_name: '', contact_email: '', country: 'USA', category: 'Electronics', lead_time_days: 14 }); setSupModal(true); }}>
                <Plus size={14} /> New Supplier
              </Button>
              <Button onClick={() => { setPoForm({ supplier_id: suppliers[0]?.id || '', order_date: new Date().toISOString().slice(0, 10), expected_delivery_date: '', inventory_item_id: invItems[0]?.id || '', quantity: 100, unit_price: invItems[0]?.unit_cost || 25, status: 'Pending' }); setPoModal(true); }}>
                <Plus size={14} /> Create PO
              </Button>
            </div>
          )
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="kpi-grid">
        <KpiCard label="Total Suppliers" value={dash.total_suppliers || 0} sub="Approved vendor network" icon={Building2} color="#2563eb" bg="#eff6ff" />
        <KpiCard label="Active / Pending POs" value={`${dash.active_purchase_orders || 0} / ${dash.pending_purchase_orders || 0}`} sub="In procurement cycle" icon={ShoppingCart} color="#0284c7" bg="#e0f2fe" />
        <KpiCard label="Inventory Value" value={`$${(dash.total_inventory_value || 0).toLocaleString()}`} sub={`${dash.total_inventory_items || 0} active SKUs`} icon={PackageCheck} color="#16a34a" bg="#dcfce7" />
        <KpiCard label="Low Stock / Shortages" value={`${dash.low_stock_items || 0} / ${dash.material_shortages || 0}`} sub="Requires replenishment" icon={TrendingDown} color="#dc2626" bg="#fee2e2" />
      </div>

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'pos' ? 'active' : ''}`} onClick={() => setTab('pos')}>Purchase Orders ({pos.length})</button>
        <button className={`tab-btn ${tab === 'suppliers' ? 'active' : ''}`} onClick={() => setTab('suppliers')}>Suppliers ({suppliers.length})</button>
      </div>

      <div className="card">
        <div className="filter-bar">
          <SearchBar value={search} onChange={setSearch} placeholder="Search suppliers or PO number..." />
        </div>

        {tab === 'pos' ? (
          <DataTable
            loading={loading}
            data={pos}
            columns={[
              { key: 'po_number', label: 'PO #', render: (r) => <strong>{r.po_number}</strong> },
              { key: 'supplier_name', label: 'Supplier' },
              { key: 'order_date', label: 'Order Date' },
              { key: 'expected_delivery_date', label: 'Expected Delivery' },
              { key: 'total_amount', label: 'Amount', render: (r) => `$${Number(r.total_amount).toLocaleString()}` },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Workflow',
                render: (r) =>
                  canWrite && (
                    <div className="actions-row">
                      {(r.status === 'Draft' || r.status === 'Pending') && (
                        <Button size="sm" variant="secondary" onClick={() => approvePO(r)}>
                          <Check size={13} /> Approve
                        </Button>
                      )}
                      {['Approved', 'Ordered', 'Partially Received'].includes(r.status) && (
                        <Button size="sm" variant="success" onClick={() => receivePO(r)}>
                          Receive All
                        </Button>
                      )}
                    </div>
                  ),
              },
            ]}
          />
        ) : (
          <DataTable
            loading={loading}
            data={suppliers}
            columns={[
              { key: 'supplier_code', label: 'Code', render: (r) => <strong>{r.supplier_code}</strong> },
              { key: 'name', label: 'Supplier Name' },
              { key: 'category', label: 'Category' },
              { key: 'country', label: 'Country' },
              { key: 'lead_time_days', label: 'Lead Time', render: (r) => `${r.lead_time_days} days` },
              { key: 'performance_score', label: 'Score', render: (r) => `${r.performance_score}%` },
              { key: 'on_time_rate', label: 'On-Time', render: (r) => `${r.on_time_rate}%` },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        )}
      </div>

      <Modal isOpen={supModal} title="Add Supplier" onClose={() => setSupModal(false)} footer={<><Button variant="secondary" onClick={() => setSupModal(false)}>Cancel</Button><Button type="submit" form="sup-form">Save Supplier</Button></>}>
        <form id="sup-form" onSubmit={handleCreateSupplier} className="form-grid">
          <div className="form-field"><label className="form-label">Code</label><input className="input" value={supForm.supplier_code} onChange={(e) => setSupForm({ ...supForm, supplier_code: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Supplier Name</label><input className="input" value={supForm.name} onChange={(e) => setSupForm({ ...supForm, name: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Contact Name</label><input className="input" value={supForm.contact_name} onChange={(e) => setSupForm({ ...supForm, contact_name: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Contact Email</label><input type="email" className="input" value={supForm.contact_email} onChange={(e) => setSupForm({ ...supForm, contact_email: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Category</label><input className="input" value={supForm.category} onChange={(e) => setSupForm({ ...supForm, category: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Lead Time (Days)</label><input type="number" className="input" value={supForm.lead_time_days} onChange={(e) => setSupForm({ ...supForm, lead_time_days: e.target.value })} /></div>
        </form>
      </Modal>

      <Modal isOpen={poModal} title="Create Purchase Order" onClose={() => setPoModal(false)} footer={<><Button variant="secondary" onClick={() => setPoModal(false)}>Cancel</Button><Button type="submit" form="po-form">Create PO</Button></>}>
        <form id="po-form" onSubmit={handleCreatePO} className="form-grid">
          <div className="form-field"><label className="form-label">Supplier</label><select className="select" value={poForm.supplier_id} onChange={(e) => setPoForm({ ...poForm, supplier_id: e.target.value })} required>{suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></div>
          <div className="form-field"><label className="form-label">Inventory Material</label><select className="select" value={poForm.inventory_item_id} onChange={(e) => { const item = invItems.find((i) => i.id === Number(e.target.value)); setPoForm({ ...poForm, inventory_item_id: e.target.value, unit_price: item?.unit_cost || poForm.unit_price }); }}>{invItems.map((i) => <option key={i.id} value={i.id}>{i.sku} - {i.name}</option>)}</select></div>
          <div className="form-field"><label className="form-label">Quantity</label><input type="number" className="input" min="1" value={poForm.quantity} onChange={(e) => setPoForm({ ...poForm, quantity: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Unit Price ($)</label><input type="number" step="0.01" className="input" min="0" value={poForm.unit_price} onChange={(e) => setPoForm({ ...poForm, unit_price: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Order Date</label><input type="date" className="input" value={poForm.order_date} onChange={(e) => setPoForm({ ...poForm, order_date: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Expected Delivery</label><input type="date" className="input" value={poForm.expected_delivery_date} onChange={(e) => setPoForm({ ...poForm, expected_delivery_date: e.target.value })} /></div>
        </form>
      </Modal>
    </div>
  );
}
