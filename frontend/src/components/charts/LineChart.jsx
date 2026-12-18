import React from 'react';
import {
  LineChart as RechartsLineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

export default function LineChart({ title, data = [], xKey = 'month', lines = [], height = 270 }) {
  return (
    <div className="card" style={{ marginBottom: 0 }}>
      {title && (
        <div className="card-header">
          <h3 className="card-title">{title}</h3>
        </div>
      )}
      {data.length === 0 ? (
        <div className="empty-state" style={{ padding: '48px 16px' }}>No trend data available</div>
      ) : (
        <div style={{ width: '100%', height }}>
          <ResponsiveContainer>
            <RechartsLineChart data={data} margin={{ top: 5, right: 16, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              {lines.map((l, idx) => (
                <Line
                  key={l.dataKey}
                  type="monotone"
                  dataKey={l.dataKey}
                  name={l.name || l.dataKey}
                  stroke={l.color || ['#2563eb', '#16a34a', '#dc2626'][idx % 3]}
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              ))}
            </RechartsLineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
