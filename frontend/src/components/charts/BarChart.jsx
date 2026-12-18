import React from 'react';
import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

export default function BarChart({ title, data = [], xKey = 'name', bars = [], height = 270 }) {
  return (
    <div className="card" style={{ marginBottom: 0 }}>
      {title && (
        <div className="card-header">
          <h3 className="card-title">{title}</h3>
        </div>
      )}
      {data.length === 0 ? (
        <div className="empty-state" style={{ padding: '48px 16px' }}>No chart data available</div>
      ) : (
        <div style={{ width: '100%', height }}>
          <ResponsiveContainer>
            <RechartsBarChart data={data} margin={{ top: 5, right: 16, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              {bars.map((b, idx) => (
                <Bar
                  key={b.dataKey}
                  dataKey={b.dataKey}
                  name={b.name || b.dataKey}
                  fill={b.color || ['#2563eb', '#16a34a', '#d97706', '#dc2626'][idx % 4]}
                  radius={[4, 4, 0, 0]}
                />
              ))}
            </RechartsBarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
