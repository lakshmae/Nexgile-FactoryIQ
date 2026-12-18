import React from 'react';
import { Search } from 'lucide-react';

export default function SearchBar({ value, onChange, placeholder = 'Search...', style = {} }) {
  return (
    <div style={{ position: 'relative', minWidth: '220px', flex: '1 1 240px', maxWidth: '340px', ...style }}>
      <Search
        size={15}
        style={{ position: 'absolute', left: '11px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }}
      />
      <input
        type="text"
        className="input"
        style={{ paddingLeft: '34px' }}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </div>
  );
}
