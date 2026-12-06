import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../api/client';

export interface AuthUser {
  id: number;
  practice_id: number | null;
  email: string;
  first_name: string;
  last_name: string;
  role: 'admin' | 'practice' | 'staff' | 'client';
  status: string;
  is_demo: boolean;
}

interface AuthCtx {
  user: AuthUser | null;
  loading: boolean;
  needsBootstrap: boolean;
  login: (email: string, password: string) => Promise<AuthUser>;
  bootstrapAdmin: (firstName: string, lastName: string, email: string, password: string) => Promise<AuthUser>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthCtx | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [needsBootstrap, setNeedsBootstrap] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const bs = await api.get<{ needs_bootstrap: boolean }>('/auth/bootstrap-status');
        setNeedsBootstrap(bs.needs_bootstrap);
      } catch {}
      if (getToken()) {
        try {
          setUser(await api.get<AuthUser>('/auth/me'));
        } catch {
          setToken(null);
        }
      }
      setLoading(false);
    })();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post<{ access_token: string; user: AuthUser }>('/auth/login', { email, password });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const bootstrapAdmin = async (firstName: string, lastName: string, email: string, password: string) => {
    const res = await api.post<{ access_token: string; user: AuthUser }>('/auth/bootstrap', {
      first_name: firstName,
      last_name: lastName,
      email,
      password,
    });
    setToken(res.access_token);
    setUser(res.user);
    setNeedsBootstrap(false);
    return res.user;
  };

  const logout = async () => {
    try { await api.post('/auth/logout'); } catch {}
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, needsBootstrap, login, bootstrapAdmin, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
