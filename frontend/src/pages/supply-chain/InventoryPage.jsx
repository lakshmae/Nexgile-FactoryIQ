import React, { useCallback, useEffect, useState } from 'react';
import { ArrowLeftRight, Plus } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import SearchBar from '../../components/common/SearchBar';
import { ErrorBanner } from '../../components/common/Loading';

export default function InventoryPage() {
  const { user } = useAuth();
  const canWrite = hasAnyRole(user, ['Supply Chain Manager', 'Production Manager']);

  const [tab, setTab] = useState('items');
  const [items, setItems] = useState({ items: [], total: 0, total_pages: 1 });
  const [transactions, setTransactions] = useState([]);
  const [forecasts, setForecasts] = useState([]);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [itemModal, setItemModal] = useState(false);
  const [itemForm, setItemForm] = useState({ sku: '', name: '', category: 'Raw Material', unit_of_measure: 'pcs', warehouse_location: '', total_stock: 100, allocated_stock: 0, minimum_stock: 50, unit_cost: 10 });
  const [txModal, setTxModal] = useState(false);
  const [txForm, setTxForm] = useState({ inventory_item_id: '', transaction_type: 'Stock In', quantity: 50, notes: '' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [iRes, txRes, fRes] = await Promise.all([
        api.get('/api/inventory', { params: { page, page_size: 15, search: search || undefined, low_stock_only: lowStockOnly } }),
        api.get('/api/inventory/transactions', { params: { page_size: 30 } }),
        api.get('/api/inventory/forecasts', { params: { page_size: 30 } }),
      ]);
      setItems(iRes.data);
      setTransactions(txRes.data?.items || []);
      setForecasts(fRes.data?.items || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load inventory data.'));
    } finally {
      setLoading(false);
    }
  }, [page, search, lowStockOnly]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateItem = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/inventory', {
        ...itemForm,
        total_stock: Number(itemForm.total_stock),
        allocated_stock: Number(itemForm.allocated_stock),
        minimum_stock: Number(itemForm.minimum_stock),
        unit_cost: Number(itemForm.unit_cost),
      });
      setItemModal(false);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to add inventory item.'));
    }
  };

  const handleTransaction = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/inventory/transactions', {
        ...txForm,
        inventory_item_id: Number(txForm.inventory_item_id),
        quantity: Number(txForm.quantity),
      });
      setTxModal(false);
      loadAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to execute inventory transaction.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Inventory & Material Forecasting"
        subtitle="Track total/allocated/available stock, warehouse transactions, low-stock alerts, and MRP shortages"
        breadcrumbs={[{ label: 'Inventory' }]}
        actions={
          canWrite && (
            <div className="actions-row">
              <Button variant="secondary" onClick={() => { setTxForm({ inventory_item_id: items.items[0]?.id || '', transaction_type: 'Stock In', quantity: 50, notes: '' }); setTxModal(true); }}>
                <ArrowLeftRight size={14} /> Stock Transaction
              </Button>
              <Button onClick={() => { setItemForm({ sku: `SKU-${Math.floor(2000 + Math.random() * 7999)}`, name: '', category: 'Raw Material', unit_of_measure: 'pcs', warehouse_location: 'WH-A1', total_stock: 200, allocated_stock: 0, minimum_stock: 50, unit_cost: 15 }); setItemModal(true); }}>
                <Plus size={14} /> Add SKU
              </Button>
            </div>
          )
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'items' ? 'active' : ''}`} onClick={() => setTab('items')}>Inventory Stock ({items.total})</button>
        <button className={`tab-btn ${tab === 'transactions' ? 'active' : ''}`} onClick={() => setTab('transactions')}>Transactions ({transactions.length})</button>
        <button className={`tab-btn ${tab === 'forecasts' ? 'active' : ''}`} onClick={() => setTab('forecasts')}>Material Forecasts ({forecasts.length})</button>
      </div>

      {tab === 'items' && (
        <div className="card">
          <div className="filter-bar">
            <SearchBar value={search} onChange={(v) => { setPage(1); setSearch(v); }} placeholder="Search SKU or material name..." />
            <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', fontSize: 13 }}>
              <input type="checkbox" checked={lowStockOnly} onChange={(e) => { setPage(1); setLowStockOnly(e.target.checked); }} />
              Low Stock Alerts Only
            </label>
          </div>
          <DataTable
            loading={loading}
            data={items.items}
            page={page}
            totalPages={items.total_pages}
            total={items.total}
            onPageChange={setPage}
            columns={[
              { key: 'sku', label: 'SKU', render: (r) => <strong>{r.sku}</strong> },
              { key: 'name', label: 'Material' },
              { key: 'category', label: 'Category' },
              { key: 'warehouse_location', label: 'Location' },
              { key: 'total_stock', label: 'Total' },
              { key: 'allocated_stock', label: 'Allocated' },
              { key: 'available_stock', label: 'Available', render: (r) => <strong>{r.available_stock} {r.unit_of_measure}</strong> },
              { key: 'minimum_stock', label: 'Min' },
              { key: 'low_stock_alert', label: 'Alert', render: (r) => <StatusBadge status={r.low_stock_alert ? 'Delayed' : 'Active'} /> },
            ]}
          />
        </div>
      )}

      {tab === 'transactions' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={transactions}
            columns={[
              { key: 'item_sku', label: 'SKU', render: (r) => <strong>{r.item_sku}</strong> },
              { key: 'item_name', label: 'Material' },
              { key: 'transaction_type', label: 'Type', render: (r) => <StatusBadge status={r.transaction_type === 'Stock Out' ? 'At Risk' : 'Active'} /> },
              { key: 'quantity', label: 'Qty' },
              { key: 'previous_stock', label: 'Before' },
              { key: 'new_stock', label: 'After' },
              { key: 'notes', label: 'Notes' },
            ]}
          />
        </div>
      )}

      {tab === 'forecasts' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={forecasts}
            columns={[
              { key: 'forecast_period', label: 'Period', render: (r) => <strong>{r.forecast_period}</strong> },
              { key: 'item_sku', label: 'SKU' },
              { key: 'item_name', label: 'Material' },
              { key: 'expected_demand', label: 'Expected Demand' },
              { key: 'available_stock', label: 'Available Stock' },
              {
                key: 'shortage_quantity',
                label: 'Shortage',
                render: (r) => (r.shortage_quantity > 0 ? <span className="badge badge-red">-{r.shortage_quantity}</span> : <span className="badge badge-green">Covered</span>),
              },
            ]}
          />
        </div>
      )}

      <Modal isOpen={itemModal} title="Add Inventory Item" onClose={() => setItemModal(false)} footer={<><Button variant="secondary" onClick={() => setItemModal(false)}>Cancel</Button><Button type="submit" form="inv-form">Save Item</Button></>}>
        <form id="inv-form" onSubmit={handleCreateItem} className="form-grid">
          <div className="form-field"><label className="form-label">SKU</label><input className="input" value={itemForm.sku} onChange={(e) => setItemForm({ ...itemForm, sku: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Name</label><input className="input" value={itemForm.name} onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Category</label><input className="input" value={itemForm.category} onChange={(e) => setItemForm({ ...itemForm, category: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Location</label><input className="input" value={itemForm.warehouse_location} onChange={(e) => setItemForm({ ...itemForm, warehouse_location: e.target.value })} /></div>
          <div className="form-field"><label className="form-label">Total Stock</label><input type="number" className="input" value={itemForm.total_stock} onChange={(e) => setItemForm({ ...itemForm, total_stock: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Minimum Stock</label><input type="number" className="input" value={itemForm.minimum_stock} onChange={(e) => setItemForm({ ...itemForm, minimum_stock: e.target.value })} required /></div>
        </form>
      </Modal>

      <Modal isOpen={txModal} title="Record Inventory Transaction" onClose={() => setTxModal(false)} footer={<><Button variant="secondary" onClick={() => setTxModal(false)}>Cancel</Button><Button type="submit" form="tx-form">Execute Transaction</Button></>}>
        <form id="tx-form" onSubmit={handleTransaction} className="form-grid">
          <div className="form-field full"><label className="form-label">Inventory Item</label><select className="select" value={txForm.inventory_item_id} onChange={(e) => setTxForm({ ...txForm, inventory_item_id: e.target.value })} required>{items.items.map((i) => <option key={i.id} value={i.id}>{i.sku} - {i.name} (Avail: {i.available_stock})</option>)}</select></div>
          <div className="form-field"><label className="form-label">Transaction Type</label><select className="select" value={txForm.transaction_type} onChange={(e) => setTxForm({ ...txForm, transaction_type: e.target.value })}><option value="Stock In">Stock In</option><option value="Stock Out">Stock Out</option><option value="Allocation">Allocation</option><option value="Material Transfer">Material Transfer</option><option value="Material Adjustment">Material Adjustment</option></select></div>
          <div className="form-field"><label className="form-label">Quantity</label><input type="number" className="input" min="0.01" step="0.01" value={txForm.quantity} onChange={(e) => setTxForm({ ...txForm, quantity: e.target.value })} required /></div>
          <div className="form-field full"><label className="form-label">Notes</label><textarea className="textarea" rows={2} value={txForm.notes} onChange={(e) => setTxForm({ ...txForm, notes: e.target.value })} /></div>
        </form>
      </Modal>
    </div>
  );
}
