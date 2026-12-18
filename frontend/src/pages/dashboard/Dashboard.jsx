import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  FolderKanban,
  PackageCheck,
  ShieldAlert,
  Truck,
  Wrench,
} from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import PageHeader from '../../components/common/PageHeader';
import KpiCard from '../../components/common/KpiCard';
import Loading, { ErrorBanner } from '../../components/common/Loading';
import StatusBadge from '../../components/common/StatusBadge';
import PieChart from '../../components/charts/PieChart';
import BarChart from '../../components/charts/BarChart';
import LineChart from '../../components/charts/LineChart';

export default function Dashboard() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [execData, setExecData] = useState(null);
  const [projAnalytics, setProjAnalytics] = useState(null);
  const [prodAnalytics, setProdAnalytics] = useState(null);
  const [upcomingMilestones, setUpcomingMilestones] = useState([]);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [execRes, projRes, prodRes, msRes] = await Promise.all([
          api.get('/api/analytics/executive'),
          api.get('/api/analytics/projects'),
          api.get('/api/analytics/production'),
          api.get('/api/milestones', { params: { page: 1, page_size: 8 } }),
        ]);
        if (!active) return;
        setExecData(execRes.data);
        setProjAnalytics(projRes.data);
        setProdAnalytics(prodRes.data);
        setUpcomingMilestones(msRes.data?.items || []);
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Failed to load dashboard metrics.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <Loading text="Loading Manufacturing Excellence Dashboard..." />;

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name || 'User'}`}
        subtitle={`Operational overview for ${user?.role?.name || 'Portal'}${user?.customer ? ` — ${user.customer.name}` : ''}`}
        breadcrumbs={[{ label: 'Dashboard' }]}
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      {execData && (
        <div className="kpi-grid">
          <KpiCard
            label="Total Projects"
            value={execData.total_projects}
            sub={`${execData.active_projects} active · ${execData.completed_projects} completed`}
            icon={FolderKanban}
            color="#2563eb"
            bg="#eff6ff"
          />
          <KpiCard
            label="Delayed Projects"
            value={execData.delayed_projects}
            sub="Requires schedule attention"
            icon={AlertTriangle}
            color="#dc2626"
            bg="#fee2e2"
          />
          <KpiCard
            label="Total Production"
            value={execData.total_production.toLocaleString()}
            sub={`Yield ${execData.average_production_yield_pct}%`}
            icon={Activity}
            color="#16a34a"
            bg="#dcfce7"
          />
          <KpiCard
            label="Defect Rate"
            value={`${execData.overall_defect_rate_pct}%`}
            sub="Across recorded production lots"
            icon={ShieldAlert}
            color="#d97706"
            bg="#fef3c7"
          />
          <KpiCard
            label="Inventory Availability"
            value={`${execData.inventory_availability_pct}%`}
            sub="Items above minimum stock"
            icon={PackageCheck}
            color="#0284c7"
            bg="#e0f2fe"
          />
          <KpiCard
            label="On-Time Delivery"
            value={`${execData.on_time_delivery_pct}%`}
            sub="Delivered on/before schedule"
            icon={Truck}
            color="#16a34a"
            bg="#dcfce7"
          />
          <KpiCard
            label="Open Service Requests"
            value={execData.open_service_requests}
            sub="Active RMA & warranty cases"
            icon={Wrench}
            color="#7c3aed"
            bg="#f3e8ff"
          />
          <KpiCard
            label="Completed Projects"
            value={execData.completed_projects}
            sub="Delivered to production"
            icon={CheckCircle2}
            color="#2563eb"
            bg="#eff6ff"
          />
        </div>
      )}

      <div className="charts-grid">
        <PieChart
          title="Project Status Distribution"
          data={projAnalytics?.status_distribution || []}
        />
        <BarChart
          title="Monthly Production: Planned vs Actual"
          data={prodAnalytics?.monthly_production || []}
          xKey="month"
          bars={[
            { dataKey: 'planned', name: 'Planned', color: '#94a3b8' },
            { dataKey: 'actual', name: 'Actual', color: '#2563eb' },
            { dataKey: 'good', name: 'Good Units', color: '#16a34a' },
          ]}
        />
      </div>

      <div className="charts-grid">
        <LineChart
          title="Production Yield & Defect Trend (%)"
          data={prodAnalytics?.monthly_production || []}
          xKey="month"
          lines={[
            { dataKey: 'yield_pct', name: 'Yield %', color: '#16a34a' },
            { dataKey: 'defect_rate_pct', name: 'Defect Rate %', color: '#dc2626' },
          ]}
        />
        <BarChart
          title="Active Project Progress (%)"
          data={projAnalytics?.progress_by_project || []}
          xKey="name"
          bars={[{ dataKey: 'progress', name: 'Progress %', color: '#2563eb' }]}
        />
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Upcoming & Overdue Milestones</h3>
          <Link to="/projects" className="btn btn-secondary btn-sm">
            View All Projects
          </Link>
        </div>
        {upcomingMilestones.length === 0 ? (
          <div className="empty-state">No milestones recorded yet.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Milestone</th>
                  <th>Project</th>
                  <th>Owner</th>
                  <th>Planned Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {upcomingMilestones.map((m) => (
                  <tr key={m.id}>
                    <td style={{ fontWeight: 600 }}>{m.title}</td>
                    <td>
                      <Link to={`/projects/${m.project_id}`} style={{ color: 'var(--primary)', fontWeight: 500 }}>
                        {m.project_name}
                      </Link>
                    </td>
                    <td>{m.owner_name || 'Unassigned'}</td>
                    <td>{m.planned_date}</td>
                    <td>
                      <StatusBadge status={m.is_overdue ? 'Overdue' : m.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
