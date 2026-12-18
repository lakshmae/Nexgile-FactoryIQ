import React, { useCallback, useEffect, useState } from 'react';
import { Activity, CheckCircle2, Gauge, Layers, Plus, AlertCircle } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { productionService } from '../../services/productionService';
import { projectService } from '../../services/projectService';
import { useAuth } from '../../context/AuthContext';
import { hasAnyRole } from '../../utils/permissions';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import DataTable from '../../components/common/DataTable';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import SearchBar from '../../components/common/SearchBar';
import BarChart from '../../components/charts/BarChart';
import { ErrorBanner } from '../../components/common/Loading';

export default function ProductionDashboard() {
  const { user } = useAuth();
  const canWriteProd = hasAnyRole(user, ['Production Manager', 'Production Operator']);
  const canWriteWO = hasAnyRole(user, ['Project Manager', 'Production Manager', 'Engineering Manager']);

  const [tab, setTab] = useState('overview');
  const [summary, setSummary] = useState(null);
  const [records, setRecords] = useState({ items: [], total: 0, total_pages: 1 });
  const [workOrders, setWorkOrders] = useState({ items: [], total: 0, total_pages: 1 });
  const [lines, setLines] = useState([]);
  const [projects, setProjects] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [recPage, setRecPage] = useState(1);
  const [woPage, setWoPage] = useState(1);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [recModal, setRecModal] = useState(false);
  const [recForm, setRecForm] = useState({
    project_id: '', work_order_id: '', facility_id: '', production_line_id: '',
    shift: 'Shift A', production_date: new Date().toISOString().slice(0, 10),
    planned_quantity: 100, actual_quantity: 95, wip_quantity: 10, defective_quantity: 2, rework_quantity: 1, notes: '',
  });

  const [woModal, setWoModal] = useState(false);
  const [woForm, setWoForm] = useState({
    work_order_number: '', project_id: '', facility_id: '', production_line_id: '',
    product_name: '', part_number: '', target_quantity: 250, stage: 'Assembly', status: 'In Progress', cycle_time_minutes: 15,
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [sumData, recData, woData, lineData] = await Promise.all([
        productionService.getSummary(),
        productionService.listRecords({ page: recPage, page_size: 12, search: search || undefined }),
        productionService.listWorkOrders({ page: woPage, page_size: 12, search: search || undefined }),
        productionService.listLines(),
      ]);
      setSummary(sumData);
      setRecords(recData);
      setWorkOrders(woData);
      setLines(lineData);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load production data.'));
    } finally {
      setLoading(false);
    }
  }, [recPage, woPage, search]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    Promise.all([
      projectService.list({ page_size: 100 }),
      api.get('/api/facilities', { params: { page_size: 100 } }),
    ])
      .then(([pRes, fRes]) => {
        setProjects(pRes.items || []);
        setFacilities(fRes.data?.items || []);
      })
      .catch(() => {});
  }, []);

  const handleCreateRecord = async (e) => {
    e.preventDefault();
    try {
      await productionService.createRecord({
        ...recForm,
        project_id: Number(recForm.project_id),
        work_order_id: Number(recForm.work_order_id),
        facility_id: recForm.facility_id ? Number(recForm.facility_id) : null,
        production_line_id: recForm.production_line_id ? Number(recForm.production_line_id) : null,
        planned_quantity: Number(recForm.planned_quantity),
        actual_quantity: Number(recForm.actual_quantity),
        wip_quantity: Number(recForm.wip_quantity),
        defective_quantity: Number(recForm.defective_quantity),
        rework_quantity: Number(recForm.rework_quantity),
      });
      setRecModal(false);
      loadData();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to record production run.'));
    }
  };

  const handleCreateWO = async (e) => {
    e.preventDefault();
    try {
      await productionService.createWorkOrder({
        ...woForm,
        project_id: Number(woForm.project_id),
        facility_id: woForm.facility_id ? Number(woForm.facility_id) : null,
        production_line_id: woForm.production_line_id ? Number(woForm.production_line_id) : null,
        target_quantity: Number(woForm.target_quantity),
        cycle_time_minutes: Number(woForm.cycle_time_minutes),
      });
      setWoModal(false);
      loadData();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create work order.'));
    }
  };

  const kpis = summary?.kpis || {};

  return (
    <div>
      <PageHeader
        title="Production Visibility & Work Orders"
        subtitle="Track work orders, shift output, WIP, yield efficiency, and factory line capacity"
        breadcrumbs={[{ label: 'Production' }]}
        actions={
          <div className="actions-row">
            {canWriteWO && (
              <Button
                variant="secondary"
                onClick={() => {
                  setWoForm({
                    work_order_number: `WO-26-${Math.floor(2000 + Math.random() * 7999)}`,
                    project_id: projects[0]?.id || '',
                    facility_id: facilities[0]?.id || '',
                    production_line_id: lines[0]?.id || '',
                    product_name: projects[0]?.name || '',
                    part_number: 'PN-NEW-01',
                    target_quantity: 250,
                    stage: 'Assembly',
                    status: 'In Progress',
                    cycle_time_minutes: 15,
                  });
                  setWoModal(true);
                }}
              >
                <Plus size={15} /> New Work Order
              </Button>
            )}
            {canWriteProd && (
              <Button
                onClick={() => {
                  const firstWo = workOrders.items[0];
                  setRecForm((prev) => ({
                    ...prev,
                    project_id: firstWo?.project_id || projects[0]?.id || '',
                    work_order_id: firstWo?.id || '',
                    facility_id: firstWo?.facility_id || facilities[0]?.id || '',
                    production_line_id: firstWo?.production_line_id || lines[0]?.id || '',
                  }));
                  setRecModal(true);
                }}
              >
                <Plus size={15} /> Log Production
              </Button>
            )}
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="kpi-grid">
        <KpiCard label="Target Production" value={(kpis.total_target || 0).toLocaleString()} sub="Planned units" icon={Layers} color="#2563eb" bg="#eff6ff" />
        <KpiCard label="Actual Output" value={(kpis.actual_production || 0).toLocaleString()} sub={`Achievement ${kpis.efficiency_pct || 0}%`} icon={Activity} color="#16a34a" bg="#dcfce7" />
        <KpiCard label="Good Units / Yield" value={(kpis.good_units || 0).toLocaleString()} sub={`Yield ${kpis.yield_pct || 0}% · WIP ${kpis.wip || 0}`} icon={CheckCircle2} color="#0284c7" bg="#e0f2fe" />
        <KpiCard label="Defects & Rework" value={`${kpis.defective_units || 0} / ${kpis.rework_quantity || 0}`} sub={`Defect Rate ${kpis.defect_rate_pct || 0}%`} icon={AlertCircle} color="#dc2626" bg="#fee2e2" />
      </div>

      <div className="tabs-bar">
        <button className={`tab-btn ${tab === 'overview' ? 'active' : ''}`} onClick={() => setTab('overview')}>Analytics & Shifts</button>
        <button className={`tab-btn ${tab === 'records' ? 'active' : ''}`} onClick={() => setTab('records')}>Production Logs ({records.total})</button>
        <button className={`tab-btn ${tab === 'workorders' ? 'active' : ''}`} onClick={() => setTab('workorders')}>Work Orders ({workOrders.total})</button>
        <button className={`tab-btn ${tab === 'capacity' ? 'active' : ''}`} onClick={() => setTab('capacity')}>Line Capacity ({lines.length})</button>
      </div>

      {tab === 'overview' && (
        <div className="charts-grid">
          <BarChart
            title="Shift-Wise Production Performance"
            data={summary?.by_shift || []}
            xKey="shift"
            bars={[
              { dataKey: 'planned', name: 'Planned', color: '#94a3b8' },
              { dataKey: 'actual', name: 'Actual', color: '#2563eb' },
              { dataKey: 'good', name: 'Good', color: '#16a34a' },
            ]}
          />
          <BarChart
            title="Site-Wise Production Output"
            data={summary?.by_site || []}
            xKey="site"
            bars={[
              { dataKey: 'actual', name: 'Actual Units', color: '#2563eb' },
              { dataKey: 'defective', name: 'Defects', color: '#dc2626' },
            ]}
          />
        </div>
      )}

      {tab === 'records' && (
        <div className="card">
          <div className="filter-bar">
            <SearchBar value={search} onChange={(v) => { setRecPage(1); setSearch(v); }} placeholder="Search production records..." />
          </div>
          <DataTable
            loading={loading}
            data={records.items}
            page={recPage}
            totalPages={records.total_pages}
            total={records.total}
            onPageChange={setRecPage}
            columns={[
              { key: 'production_date', label: 'Date' },
              { key: 'shift', label: 'Shift' },
              { key: 'work_order_number', label: 'Work Order', render: (r) => <strong>{r.work_order_number}</strong> },
              { key: 'project_name', label: 'Project' },
              { key: 'line_name', label: 'Line' },
              { key: 'planned_quantity', label: 'Planned' },
              { key: 'actual_quantity', label: 'Actual' },
              { key: 'good_units', label: 'Good' },
              { key: 'defective_quantity', label: 'Defects' },
              { key: 'yield_pct', label: 'Yield %', render: (r) => <StatusBadge status={r.yield_pct >= 95 ? 'Pass' : 'At Risk'} /> },
            ]}
          />
        </div>
      )}

      {tab === 'workorders' && (
        <div className="card">
          <div className="filter-bar">
            <SearchBar value={search} onChange={(v) => { setWoPage(1); setSearch(v); }} placeholder="Search work order or product..." />
          </div>
          <DataTable
            loading={loading}
            data={workOrders.items}
            page={woPage}
            totalPages={workOrders.total_pages}
            total={workOrders.total}
            onPageChange={setWoPage}
            columns={[
              { key: 'work_order_number', label: 'WO #', render: (r) => <strong>{r.work_order_number}</strong> },
              { key: 'product_name', label: 'Product' },
              { key: 'project_name', label: 'Project' },
              { key: 'line_name', label: 'Line' },
              { key: 'stage', label: 'Stage' },
              { key: 'cycle_time_minutes', label: 'Cycle Time', render: (r) => `${r.cycle_time_minutes} min` },
              { key: 'progress_pct', label: 'Qty Progress', render: (r) => `${r.completed_quantity} / ${r.target_quantity} (${r.progress_pct}%)` },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'capacity' && (
        <div className="card">
          <DataTable
            loading={loading}
            data={lines}
            columns={[
              { key: 'line_code', label: 'Line Code', render: (r) => <strong>{r.line_code}</strong> },
              { key: 'name', label: 'Line Name' },
              { key: 'facility_name', label: 'Facility' },
              { key: 'hourly_capacity', label: 'Hourly Cap' },
              { key: 'daily_capacity', label: 'Daily Cap' },
              {
                key: 'utilization_pct',
                label: 'Utilization',
                render: (r) => (
                  <div style={{ minWidth: 110 }}>
                    <div style={{ fontSize: 12, marginBottom: 3 }}><Gauge size={12} style={{ verticalAlign: 'middle' }} /> {r.utilization_pct}%</div>
                    <div className="progress-track"><div className="progress-fill" style={{ width: `${r.utilization_pct}%` }} /></div>
                  </div>
                ),
              },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      <Modal
        isOpen={recModal}
        title="Record Shift Production"
        onClose={() => setRecModal(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setRecModal(false)}>Cancel</Button>
            <Button type="submit" form="prod-rec-form">Save Production Log</Button>
          </>
        }
      >
        <form id="prod-rec-form" onSubmit={handleCreateRecord} className="form-grid">
          <div className="form-field">
            <label className="form-label">Work Order</label>
            <select className="select" value={recForm.work_order_id} onChange={(e) => {
              const wo = workOrders.items.find((w) => w.id === Number(e.target.value));
              setRecForm({
                ...recForm,
                work_order_id: e.target.value,
                project_id: wo?.project_id || recForm.project_id,
                facility_id: wo?.facility_id || recForm.facility_id,
                production_line_id: wo?.production_line_id || recForm.production_line_id,
              });
            }} required>
              <option value="">Select work order...</option>
              {workOrders.items.map((w) => (
                <option key={w.id} value={w.id}>{w.work_order_number} - {w.product_name}</option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Shift</label>
            <select className="select" value={recForm.shift} onChange={(e) => setRecForm({ ...recForm, shift: e.target.value })}>
              <option value="Shift A">Shift A</option>
              <option value="Shift B">Shift B</option>
              <option value="Shift C">Shift C</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Production Date</label>
            <input type="date" className="input" value={recForm.production_date} onChange={(e) => setRecForm({ ...recForm, production_date: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Planned Quantity</label>
            <input type="number" className="input" min="0" value={recForm.planned_quantity} onChange={(e) => setRecForm({ ...recForm, planned_quantity: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Actual Quantity</label>
            <input type="number" className="input" min="0" value={recForm.actual_quantity} onChange={(e) => setRecForm({ ...recForm, actual_quantity: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Defective Quantity</label>
            <input type="number" className="input" min="0" value={recForm.defective_quantity} onChange={(e) => setRecForm({ ...recForm, defective_quantity: e.target.value })} required />
          </div>
          <div className="form-field">
            <label className="form-label">Rework Quantity</label>
            <input type="number" className="input" min="0" value={recForm.rework_quantity} onChange={(e) => setRecForm({ ...recForm, rework_quantity: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">WIP Quantity</label>
            <input type="number" className="input" min="0" value={recForm.wip_quantity} onChange={(e) => setRecForm({ ...recForm, wip_quantity: e.target.value })} />
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={woModal}
        title="Generate Work Order"
        onClose={() => setWoModal(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setWoModal(false)}>Cancel</Button>
            <Button type="submit" form="wo-form">Create Work Order</Button>
          </>
        }
      >
        <form id="wo-form" onSubmit={handleCreateWO} className="form-grid">
          <div className="form-field"><label className="form-label">Work Order #</label><input className="input" value={woForm.work_order_number} onChange={(e) => setWoForm({ ...woForm, work_order_number: e.target.value })} required /></div>
          <div className="form-field">
            <label className="form-label">Project</label>
            <select className="select" value={woForm.project_id} onChange={(e) => setWoForm({ ...woForm, project_id: e.target.value })} required>
              <option value="">Select project...</option>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.project_code} - {p.name}</option>)}
            </select>
          </div>
          <div className="form-field"><label className="form-label">Product Name</label><input className="input" value={woForm.product_name} onChange={(e) => setWoForm({ ...woForm, product_name: e.target.value })} required /></div>
          <div className="form-field"><label className="form-label">Target Quantity</label><input type="number" className="input" min="1" value={woForm.target_quantity} onChange={(e) => setWoForm({ ...woForm, target_quantity: e.target.value })} required /></div>
          <div className="form-field">
            <label className="form-label">Production Line</label>
            <select className="select" value={woForm.production_line_id} onChange={(e) => setWoForm({ ...woForm, production_line_id: e.target.value })}>
              <option value="">Select line...</option>
              {lines.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
            </select>
          </div>
          <div className="form-field"><label className="form-label">Cycle Time (min)</label><input type="number" step="0.1" className="input" value={woForm.cycle_time_minutes} onChange={(e) => setWoForm({ ...woForm, cycle_time_minutes: e.target.value })} /></div>
        </form>
      </Modal>
    </div>
  );
}
