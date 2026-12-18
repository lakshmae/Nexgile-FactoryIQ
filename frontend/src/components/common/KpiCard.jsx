import React from 'react';

export default function KpiCard({ label, value, sub, icon: Icon, color = '#2563eb', bg = '#eff6ff' }) {
  return (
    <div className="kpi-card">
      <div>
        <div className="kpi-label">{label}</div>
        <div className="kpi-value">{value}</div>
        {sub && <div className="kpi-sub">{sub}</div>}
      </div>
      {Icon && (
        <div className="kpi-icon-wrap" style={{ background: bg, color }}>
          <Icon size={20} />
        </div>
      )}
    </div>
  );
}
