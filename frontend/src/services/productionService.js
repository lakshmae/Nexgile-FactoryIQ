import api from './api';

export const productionService = {
  listWorkOrders: (params) => api.get('/api/work-orders', { params }).then((r) => r.data),
  createWorkOrder: (payload) => api.post('/api/work-orders', payload).then((r) => r.data),
  updateWorkOrder: (id, payload) => api.put(`/api/work-orders/${id}`, payload).then((r) => r.data),
  deleteWorkOrder: (id) => api.delete(`/api/work-orders/${id}`).then((r) => r.data),
  listLines: (params) => api.get('/api/production/lines', { params }).then((r) => r.data),
  createLine: (payload) => api.post('/api/production/lines', payload).then((r) => r.data),
  updateLine: (id, payload) => api.put(`/api/production/lines/${id}`, payload).then((r) => r.data),
  listRecords: (params) => api.get('/api/production', { params }).then((r) => r.data),
  createRecord: (payload) => api.post('/api/production', payload).then((r) => r.data),
  updateRecord: (id, payload) => api.put(`/api/production/${id}`, payload).then((r) => r.data),
  getSummary: (params) => api.get('/api/production/summary', { params }).then((r) => r.data),
};
