export const ROLE_NAV_ACCESS = {
  'Super Admin': [
    'dashboard', 'projects', 'production', 'quality', 'supply-chain', 'inventory',
    'logistics', 'after-sales', 'documents', 'analytics', 'notifications', 'users', 'settings',
  ],
  'Customer': [
    'dashboard', 'projects', 'logistics', 'after-sales', 'documents', 'notifications', 'settings',
  ],
  'Engineering Manager': [
    'dashboard', 'projects', 'production', 'quality', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Project Manager': [
    'dashboard', 'projects', 'production', 'quality', 'supply-chain', 'logistics',
    'documents', 'analytics', 'notifications', 'settings',
  ],
  'Production Manager': [
    'dashboard', 'projects', 'production', 'quality', 'inventory', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Production Operator': [
    'dashboard', 'projects', 'production', 'quality', 'documents', 'notifications', 'settings',
  ],
  'Quality Manager': [
    'dashboard', 'projects', 'production', 'quality', 'after-sales', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Quality Engineer': [
    'dashboard', 'projects', 'production', 'quality', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Supply Chain Manager': [
    'dashboard', 'projects', 'supply-chain', 'inventory', 'logistics', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Logistics Manager': [
    'dashboard', 'projects', 'supply-chain', 'inventory', 'logistics', 'after-sales', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Service Manager': [
    'dashboard', 'after-sales', 'logistics', 'documents', 'analytics', 'notifications', 'settings',
  ],
  'Service Engineer': [
    'dashboard', 'after-sales', 'documents', 'notifications', 'settings',
  ],
};

export function hasNavAccess(roleName, moduleKey) {
  if (!roleName) return false;
  if (roleName === 'Super Admin') return true;
  const allowed = ROLE_NAV_ACCESS[roleName] || ['dashboard', 'notifications', 'settings'];
  return allowed.includes(moduleKey);
}

export function hasAnyRole(user, allowedRoles = []) {
  const roleName = user?.role?.name;
  if (!roleName) return false;
  if (roleName === 'Super Admin') return true;
  return allowedRoles.includes(roleName);
}
