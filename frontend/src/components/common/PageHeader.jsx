import React from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';

export default function PageHeader({ title, subtitle, breadcrumbs = [], actions }) {
  return (
    <div style={{ marginBottom: '20px' }}>
      {breadcrumbs.length > 0 && (
        <div className="breadcrumb no-print">
          <Link to="/" style={{ color: 'var(--primary)' }}>Home</Link>
          {breadcrumbs.map((b, i) => (
            <React.Fragment key={i}>
              <ChevronRight size={13} />
              {b.to ? (
                <Link to={b.to} style={{ color: 'var(--primary)' }}>{b.label}</Link>
              ) : (
                <span>{b.label}</span>
              )}
            </React.Fragment>
          ))}
        </div>
      )}
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1 className="page-title">{title}</h1>
          {subtitle && <p className="page-subtitle">{subtitle}</p>}
        </div>
        {actions && <div className="actions-row no-print">{actions}</div>}
      </div>
    </div>
  );
}
