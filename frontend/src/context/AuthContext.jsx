import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('factoryiq_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('factoryiq_token')));

  const clearSession = useCallback(() => {
    localStorage.removeItem('factoryiq_token');
    localStorage.removeItem('factoryiq_user');
    setUser(null);
  }, []);

  useEffect(() => {
    const token = localStorage.getItem('factoryiq_token');
    if (!token) {
      setLoading(false);
      return;
    }
    authService
      .getMe()
      .then((me) => {
        setUser(me);
        localStorage.setItem('factoryiq_user', JSON.stringify(me));
      })
      .catch(() => {
        clearSession();
      })
      .finally(() => setLoading(false));
  }, [clearSession]);

  useEffect(() => {
    const onUnauth = () => clearSession();
    window.addEventListener('factoryiq:unauthorized', onUnauth);
    return () => window.removeEventListener('factoryiq:unauthorized', onUnauth);
  }, [clearSession]);

  const login = async (username, password) => {
    const res = await authService.login(username, password);
    localStorage.setItem('factoryiq_token', res.access_token);
    localStorage.setItem('factoryiq_user', JSON.stringify(res.user));
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    await authService.logout();
    clearSession();
  };

  const refreshUser = async () => {
    const me = await authService.getMe();
    setUser(me);
    localStorage.setItem('factoryiq_user', JSON.stringify(me));
    return me;
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
