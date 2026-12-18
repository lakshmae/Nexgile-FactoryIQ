import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, CheckCheck, ExternalLink } from 'lucide-react';
import api, { getErrorMessage } from '../../services/api';
import PageHeader from '../../components/common/PageHeader';
import Button from '../../components/common/Button';
import StatusBadge from '../../components/common/StatusBadge';
import Loading, { EmptyState, ErrorBanner } from '../../components/common/Loading';

export default function Notifications() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await api.get('/api/notifications', {
        params: { page_size: 50, unread_only: unreadOnly },
      });
      setItems(data.items || []);
      setUnreadCount(data.unread_count || 0);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load notifications.'));
    } finally {
      setLoading(false);
    }
  }, [unreadOnly]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markRead = async (id) => {
    try {
      await api.put(`/api/notifications/${id}/read`);
      loadNotifications();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update notification.'));
    }
  };

  const markAllRead = async () => {
    try {
      await api.put('/api/notifications/read-all');
      loadNotifications();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to mark notifications read.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Notifications & Alerts"
        subtitle={`Real-time operational alerts (${unreadCount} unread)`}
        breadcrumbs={[{ label: 'Notifications' }]}
        actions={
          <div className="actions-row">
            <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, cursor: 'pointer' }}>
              <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
              Unread Only
            </label>
            <Button variant="secondary" onClick={markAllRead} disabled={unreadCount === 0}>
              <CheckCheck size={14} /> Mark All Read
            </Button>
          </div>
        }
      />

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      <div className="card">
        {loading ? (
          <Loading />
        ) : items.length === 0 ? (
          <EmptyState title="No notifications" description="You are all caught up on alerts and workflow events." />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {items.map((n) => (
              <div
                key={n.id}
                style={{
                  padding: 14,
                  borderRadius: 8,
                  border: '1px solid var(--border-color)',
                  background: n.is_read ? '#ffffff' : '#eff6ff',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 12,
                  flexWrap: 'wrap',
                }}
              >
                <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                  <Bell size={18} color={n.severity === 'critical' ? '#dc2626' : n.severity === 'warning' ? '#d97706' : '#2563eb'} style={{ marginTop: 2 }} />
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                      <strong>{n.title}</strong>
                      <StatusBadge status={n.severity === 'critical' ? 'Critical' : n.severity === 'warning' ? 'At Risk' : 'Active'} />
                      <span className="badge badge-gray">{n.category}</span>
                    </div>
                    <p style={{ color: 'var(--text-secondary)', marginTop: 4 }}>{n.message}</p>
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                      {new Date(n.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>
                <div className="actions-row">
                  {n.link_path && (
                    <Button size="sm" variant="secondary" onClick={() => navigate(n.link_path)}>
                      <ExternalLink size={13} /> Open
                    </Button>
                  )}
                  {!n.is_read && (
                    <Button size="sm" onClick={() => markRead(n.id)}>
                      Mark Read
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
