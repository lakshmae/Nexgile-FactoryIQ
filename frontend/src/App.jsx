import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { hasNavAccess } from './utils/permissions';
import MainLayout from './components/layout/MainLayout';
import Loading from './components/common/Loading';

import Login from './pages/auth/Login';
import Dashboard from './pages/dashboard/Dashboard';
import ProjectList from './pages/projects/ProjectList';
import ProjectDetails from './pages/projects/ProjectDetails';
import ProductionDashboard from './pages/production/ProductionDashboard';
import QualityDashboard from './pages/quality/QualityDashboard';
import SupplyChainPage from './pages/supply-chain/SupplyChainPage';
import InventoryPage from './pages/supply-chain/InventoryPage';
import Shipments from './pages/logistics/Shipments';
import AfterSalesPage from './pages/after-sales/AfterSalesPage';
import DocumentLibrary from './pages/documents/DocumentLibrary';
import AnalyticsDashboard from './pages/analytics/AnalyticsDashboard';
import Notifications from './pages/notifications/Notifications';
import UserManagement from './pages/settings/UserManagement';
import Profile from './pages/settings/Profile';

function ProtectedRoute({ children, moduleKey }) {
  const { user, loading } = useAuth();
  if (loading) return <Loading text="Verifying session..." />;
  if (!user) return <Navigate to="/login" replace />;
  if (moduleKey && !hasNavAccess(user.role?.name, moduleKey)) {
    return <Navigate to="/" replace />;
  }
  return children;
}

function AppRoutes() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="projects" element={<ProtectedRoute moduleKey="projects"><ProjectList /></ProtectedRoute>} />
        <Route path="projects/:id" element={<ProtectedRoute moduleKey="projects"><ProjectDetails /></ProtectedRoute>} />
        <Route path="production" element={<ProtectedRoute moduleKey="production"><ProductionDashboard /></ProtectedRoute>} />
        <Route path="quality" element={<ProtectedRoute moduleKey="quality"><QualityDashboard /></ProtectedRoute>} />
        <Route path="supply-chain" element={<ProtectedRoute moduleKey="supply-chain"><SupplyChainPage /></ProtectedRoute>} />
        <Route path="inventory" element={<ProtectedRoute moduleKey="inventory"><InventoryPage /></ProtectedRoute>} />
        <Route path="logistics" element={<ProtectedRoute moduleKey="logistics"><Shipments /></ProtectedRoute>} />
        <Route path="after-sales" element={<ProtectedRoute moduleKey="after-sales"><AfterSalesPage /></ProtectedRoute>} />
        <Route path="documents" element={<ProtectedRoute moduleKey="documents"><DocumentLibrary /></ProtectedRoute>} />
        <Route path="documents/:id" element={<ProtectedRoute moduleKey="documents"><DocumentLibrary /></ProtectedRoute>} />
        <Route path="analytics" element={<ProtectedRoute moduleKey="analytics"><AnalyticsDashboard /></ProtectedRoute>} />
        <Route path="notifications" element={<ProtectedRoute moduleKey="notifications"><Notifications /></ProtectedRoute>} />
        <Route path="users" element={<ProtectedRoute moduleKey="users"><UserManagement /></ProtectedRoute>} />
        <Route path="settings" element={<ProtectedRoute moduleKey="settings"><Profile /></ProtectedRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
