import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, Factory, LogOut, Menu, Search } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';

export default function Navbar({ onToggleSidebar }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    api
      .get('/api/notifications', { params: { page: 1, page_size: 1, unread_only: true } })
      .then((res) => {
        if (active) setUnreadCount(res.data?.unread_count || 0);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed) {
      setResults([]);
      return;
    }
    const timer = setTimeout(() => {
      api
        .get('/api/search', { params: { q: trimmed } })
        .then((res) => setResults(res.data?.results || []))
        .catch(() => setResults([]));
    }, 250);
    return () => clearTimeout(timer);
  }, [query]);

  const initials = (user?.full_name || 'U')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button type="button" className="mobile-menu-btn" onClick={onToggleSidebar} aria-label="Toggle Menu">
          <Menu size={20} />
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, color: 'var(--text-primary)', whiteSpace: 'nowrap' }}>
          <Factory size={18} color="#2563eb" />
          <span>FactoryIQ</span>
        </div>

        <div className="global-search-box">
          <Search size={15} className="global-search-icon" />
          <input
            type="text"
            className="global-search-input"
            placeholder="Global search: projects, work orders, shipments, SKUs..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {results.length > 0 && (
            <div className="global-search-dropdown">
              {results.map((item, i) => (
                <div
                  key={`${item.type}-${item.id}-${i}`}
                  className="global-search-item"
                  onClick={() => {
                    setQuery('');
                    setResults([]);
                    navigate(item.path);
                  }}
                >
                  <span style={{ fontWeight: 500 }}>{item.title}</span>
                  <span className="badge badge-blue">{item.type}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="navbar-right">
        <button
          type="button"
          className="icon-btn"
          title="Notifications"
          onClick={() => navigate('/notifications')}
        >
          <Bell size={18} />
          {unreadCount > 0 && <span className="notif-dot">{unreadCount > 99 ? '99+' : unreadCount}</span>}
        </button>

        <div className="user-chip" onClick={() => navigate('/settings')} style={{ cursor: 'pointer' }}>
          <div className="user-avatar">{initials}</div>
          <div className="user-meta">
            <span className="user-name">{user?.full_name}</span>
            <span className="user-role">{user?.role?.name}</span>
          </div>
        </div>

        <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout} title="Logout">
          <LogOut size={15} />
          <span>Logout</span>
        </button>
      </div>
    </header>
  );
}
