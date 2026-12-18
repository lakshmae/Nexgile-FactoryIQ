import React, { useCallback, useEffect, useState } from 'react';
import { Download, Printer } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import Button from '../../components/common/Button';
import Loading, { ErrorBanner } from '../../components/common/Loading';
import PieChart from '../../components/charts/PieChart';
import BarChart from '../../components/charts/BarChart';
import LineChart from '../../components/charts/LineChart';

export default function AnalyticsDashboard() {
  const [filters, setFilters] = useState({ start_date: '', end_date: '', facility_id: '', customer_id: '', status: '' });
  const [facilities, setFacilities] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [reportType, setReportType] = useState('projects');

  const [exec, setExec] = useState({});
  const [proj, setProj] = useState({});
  const [prod, setProd] = useState({});
  const [qual, setQual] = useState({});
  const [inv, setInv] = useState({});
  const [ship, setShip] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params[k] = v;
      });
      const [eRes, pRes, prRes, qRes, iRes, sRes] = await Promise.all([
        api.get('/api/analytics/executive', { params }),
        api.get('/api/analytics/projects', { params }),
        api.get('/api/analytics/production', { params }),
        api.get('/api/analytics/quality', { params }),
        api.get('/api/analytics/inventory', { params }),
        api.get('/api/analytics/shipments', { params }),
      ]);
      setExec(eRes.data || {});
      setProj(pRes.data || {});
      setProd(prRes.data || {});
      setQual(qRes.data || {});
      setInv(iRes.data || {});
      setShip(sRes.data || {});
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load analytics data.'));
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  useEffect(() => {
    Promise.all([
      api.get('/api/facilities', { params: { page_size: 100 } }),
      api.get('/api/customers', { params: { page_size: 100 } }),
    ])
      .then(([f, c]) => {
        setFacilities(f.data?.items || []);
        setCustomers(c.data?.items || []);
      })
      .catch(() => {});
  }, []);

  const exportFile = async (format) => {
    try {
      const res = await api.get('/api/analytics/export', {
        params: { report_type: reportType, format },
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `factoryiq_${reportType}_report.${format}`;
      a.click();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to export report.'));
    }
  };

  if (loading) return <Loading text="Computing real-time enterprise analytics..." />;

  return (
    <div>
      <PageHeader
        title="Executive Analytics & Reporting"
        subtitle="Real-time KPIs across projects, production, quality, inventory, suppliers, logistics, and after-sales"
        breadcrumbs={[{ label: 'Analytics' }]}
        actions={
          <div className="actions-row">
            <select className="select" style={{ width: 150 }} value={reportType} onChange={(e) => setReportType(e.target.value)}>
              <option value="projects">Projects</option>
              <option value="production">Production</option>
              <option value="quality">Quality Defects</option>
              <option value="inventory">Inventory</option>
              <option value="shipments">Shipments</option>
            </select>
            <Button variant="secondary" onClick={() => exportFile('csv')}><Download size={14} /> Export CSV</Button>
            <Button variant="secondary" onClick={() => exportFile('xlsx')}><Download size={14} /> Export Excel</Button>
            <Button onClick={() => window.print()}><Printer size={14} /> Print / PDF</Button>
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="card no-print">
        <div className="filter-bar" style={{ marginBottom: 0 }}>
          <input type="date" className="input" style={{ width: 160 }} value={filters.start_date} onChange={(e) => setFilters({ ...filters, start_date: e.target.value })} />
          <input type="date" className="input" style={{ width: 160 }} value={filters.end_date} onChange={(e) => setFilters({ ...filters, end_date: e.target.value })} />
          <select className="select" style={{ width: 190 }} value={filters.facility_id} onChange={(e) => setFilters({ ...filters, facility_id: e.target.value })}>
            <option value="">All Manufacturing Sites</option>
            {facilities.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
          <select className="select" style={{ width: 190 }} value={filters.customer_id} onChange={(e) => setFilters({ ...filters, customer_id: e.target.value })}>
            <option value="">All Customers</option>
            {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select className="select" style={{ width: 150 }} value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
            <option value="">All Statuses</option>
            <option value="On Track">On Track</option>
            <option value="At Risk">At Risk</option>
            <option value="Delayed">Delayed</option>
            <option value="Completed">Completed</option>
          </select>
        </div>
      </div>

      <div className="kpi-grid">
        <KpiCard label="Total Projects" value={exec.total_projects || 0} sub={`${exec.active_projects || 0} active · ${exec.delayed_projects || 0} delayed`} />
        <KpiCard label="Total Production" value={(exec.total_production || 0).toLocaleString()} sub={`Avg Yield ${exec.average_production_yield_pct || 0}%`} />
        <KpiCard label="Overall Defect Rate" value={`${exec.overall_defect_rate_pct || 0}%`} sub={`Inventory Avail ${exec.inventory_availability_pct || 0}%`} />
        <KpiCard label="On-Time Delivery" value={`${exec.on_time_delivery_pct || 0}%`} sub={`${exec.open_service_requests || 0} open service cases`} />
      </div>

      <div className="charts-grid">
        <PieChart title="1. Project Status Distribution" data={proj.status_distribution || []} />
        <BarChart
          title="2. Monthly Production (Planned vs Actual vs Good)"
          data={prod.monthly_production || []}
          xKey="month"
          bars={[
            { dataKey: 'planned', name: 'Planned', color: '#94a3b8' },
            { dataKey: 'actual', name: 'Actual', color: '#2563eb' },
            { dataKey: 'good', name: 'Good', color: '#16a34a' },
          ]}
        />
        <LineChart
          title="3. Production Trend (Yield % & Defect %)"
          data={prod.monthly_production || []}
          xKey="month"
          lines={[
            { dataKey: 'yield_pct', name: 'Yield %', color: '#16a34a' },
            { dataKey: 'defect_rate_pct', name: 'Defect Rate %', color: '#dc2626' },
          ]}
        />
        <BarChart
          title="4. Defect Category Breakdown"
          data={qual.defect_categories || []}
          xKey="category"
          bars={[{ dataKey: 'count', name: 'Units Affected', color: '#dc2626' }]}
        />
        <BarChart
          title="5. Inventory Distribution by Category"
          data={inv.inventory_distribution || []}
          xKey="category"
          bars={[
            { dataKey: 'total_stock', name: 'Total Stock', color: '#2563eb' },
            { dataKey: 'available_stock', name: 'Available Stock', color: '#16a34a' },
          ]}
        />
        <PieChart
          title="6. Shipment Status Distribution"
          data={ship.shipment_status || []}
          nameKey="status"
          valueKey="count"
        />
        <BarChart
          title="7. Supplier Performance Scorecard"
          data={inv.supplier_performance || []}
          xKey="name"
          bars={[
            { dataKey: 'performance_score', name: 'Score', color: '#2563eb' },
            { dataKey: 'on_time_rate', name: 'On-Time %', color: '#16a34a' },
          ]}
        />
        <LineChart
          title="8. Monthly RMA Request Trend"
          data={ship.monthly_rma_trend || []}
          xKey="month"
          lines={[{ dataKey: 'count', name: 'RMA Requests', color: '#d97706' }]}
        />
      </div>
    </div>
  );
}
