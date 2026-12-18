import React from 'react';
import { PieChart as RechartsPieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const DEFAULT_COLORS = ['#16a34a', '#d97706', '#dc2626', '#2563eb', '#0ea5e9', '#64748b'];

const STATUS_COLOR_MAP = {
  'On Track': '#16a34a',
  'At Risk': '#d97706',
  Delayed: '#dc2626',
  Completed: '#2563eb',
  Delivered: '#16a34a',
  'In Transit': '#2563eb',
  Dispatched: '#0ea5e9',
};

export default function PieChart({ title, data = [], nameKey = 'name', valueKey = 'value', height = 270 }) {
  return (
    <div className="card" style={{ marginBottom: 0 }}>
      {title && (
        <div className="card-header">
          <h3 className="card-title">{title}</h3>
        </div>
      )}
      {data.length === 0 ? (
        <div className="empty-state" style={{ padding: '48px 16px' }}>No distribution data available</div>
      ) : (
        <div style={{ width: '100%', height }}>
          <ResponsiveContainer>
            <RechartsPieChart>
              <Pie
                data={data}
                dataKey={valueKey}
                nameKey={nameKey}
                cx="50%"
                cy="50%"
                innerRadius={52}
                outerRadius={88}
                paddingAngle={3}
              >
                {data.map((entry, idx) => (
                  <Cell
                    key={`cell-${idx}`}
                    fill={STATUS_COLOR_MAP[entry[nameKey]] || DEFAULT_COLORS[idx % DEFAULT_COLORS.length]}
                  />
                ))}
              </Pie>
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
            </RechartsPieChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
