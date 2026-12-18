import React from 'react';
import { Inbox, Loader2 } from 'lucide-react';

export function Loading({ text = 'Loading data...' }) {
  return (
    <div className="loading-state">
      <Loader2 size={20} style={{ animation: 'spin 1s linear infinite' }} />
      <span>{text}</span>
      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

export function EmptyState({ title = 'No records found', description = 'Try adjusting your filters or create a new record.' }) {
  return (
    <div className="empty-state">
      <Inbox size={36} style={{ marginBottom: '10px', opacity: 0.45 }} />
      <div style={{ fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>{title}</div>
      <div style={{ fontSize: '13px' }}>{description}</div>
    </div>
  );
}

export function ErrorBanner({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div className="alert alert-error">
      <span>{message}</span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          style={{ background: 'none', border: 'none', cursor: 'pointer', fontWeight: 700, color: 'inherit' }}
        >
          ✕
        </button>
      )}
    </div>
  );
}

export default Loading;
