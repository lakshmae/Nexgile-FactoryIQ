import api from './api';

export const projectService = {
  list: (params) => api.get('/api/projects', { params }).then((r) => r.data),
  get: (id) => api.get(`/api/projects/${id}`).then((r) => r.data),
  create: (payload) => api.post('/api/projects', payload).then((r) => r.data),
  update: (id, payload) => api.put(`/api/projects/${id}`, payload).then((r) => r.data),
  remove: (id) => api.delete(`/api/projects/${id}`).then((r) => r.data),
  listMembers: (id) => api.get(`/api/projects/${id}/members`).then((r) => r.data),
  addMember: (id, payload) => api.post(`/api/projects/${id}/members`, payload).then((r) => r.data),
  listMilestones: (id) => api.get(`/api/projects/${id}/milestones`).then((r) => r.data),
  listAllMilestones: (params) => api.get('/api/milestones', { params }).then((r) => r.data),
  createMilestone: (payload) => api.post('/api/milestones', payload).then((r) => r.data),
  updateMilestone: (id, payload) => api.put(`/api/milestones/${id}`, payload).then((r) => r.data),
  deleteMilestone: (id) => api.delete(`/api/milestones/${id}`).then((r) => r.data),
};
