import api from './api';

export const authService = {
  async login(username, password) {
    const { data } = await api.post('/api/auth/login', { username, password });
    return data;
  },
  async getMe() {
    const { data } = await api.get('/api/auth/me');
    return data;
  },
  async updateProfile(payload) {
    const { data } = await api.put('/api/auth/profile', payload);
    return data;
  },
  async changePassword(current_password, new_password) {
    const { data } = await api.post('/api/auth/change-password', { current_password, new_password });
    return data;
  },
  async logout() {
    try {
      await api.post('/api/auth/logout');
    } catch {
      // Ignore logout network error when token already expired
    }
  },
};
