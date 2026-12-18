import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  Boxes,
  Factory,
  FileText,
  FolderKanban,
  LayoutDashboard,
  PackageSearch,
  Settings,
  ShieldCheck,
  Truck,
  Users,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { hasNavAccess } from '../../utils/permissions';

const NAV_ITEMS = [
  { key: 'dashboard', label: 'Dashboard', to: '/', icon: LayoutDashboard },
  { key: 'projects', label: 'Projects', to: '/projects', icon: FolderKanban },
  { key: 'production', label: 'Production', to: '/production', icon: Activity },
  { key: 'quality', label: 'Quality', to: '/quality', icon: ShieldCheck },
  { key: 'supply-chain', label: 'Supply Chain', to: '/supply-chain', icon: PackageSearch },
  { key: 'inventory', label: 'Inventory', to: '/inventory', icon: Boxes },
  { key: 'logistics', label: 'Logistics', to: '/logistics', icon: Truck },
  { key: 'after-sales', label: 'After-Sales', to: '/after-sales', icon: Wrench },
  { key: 'documents', label: 'Documents', to: '/documents', icon: FileText },
  { key: 'analytics', label: 'Analytics', to: '/analytics', icon: BarChart3 },
  { key: 'notifications', label: 'Notifications', to: '/notifications', icon: Bell },
  { key: 'users', label: 'User Management', to: '/users', icon: Users },
  { key: 'settings', label: 'Settings', to: '/settings', icon: Settings },
];

export default function Sidebar({ isOpen, onClose }) {
  const { user } = useAuth();
  const roleName = user?.role?.name || '';

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-brand">
        <div className="brand-icon">
          <Factory size={20} />
        </div>
        <div>
          <div className="brand-text-title">Nexgile–FactoryIQ</div>
          <span className="brand-text-sub">Manufacturing Excellence</span>
        </div>
      </div>

      <nav className="sidebar-nav">
        {NAV_ITEMS.filter((item) => hasNavAccess(roleName, item.key)).map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.key}
              to={item.to}
              end={item.to === '/'}
              onClick={onClose}
              className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div>Portal v1.0</div>
        <div style={{ color: '#cbd5e1', fontWeight: 600, marginTop: 2 }}>{roleName}</div>
      </div>
    </aside>
  );
}
