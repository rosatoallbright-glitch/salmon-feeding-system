import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { apiClient, clearTokens, onAuthChange, refresh } from '../lib/api-client';
import type { User } from '../types';

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshSession = useCallback(async () => {
    const ok = await refresh();
    if (!ok) {
      setUser(null);
      setIsLoading(false);
      return false;
    }
    try {
      const me = await apiClient.getMe();
      setUser(me);
      return true;
    } catch {
      setUser(null);
      return false;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    (async () => {
      const ok = await refreshSession();
      if (!mounted) return;
      if (!ok) setIsLoading(false);
    })();
    return () => {
      mounted = false;
    };
  }, [refreshSession]);

  useEffect(() =>
    onAuthChange((access) => {
      if (access) return;
      setUser(null);
    }),
  []);

  const login = useCallback(
    async (username: string, password: string) => {
      await apiClient.login(username, password);
      const me = await apiClient.getMe();
      setUser(me);
    },
    [],
  );

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isLoading,
      isAuthenticated: user !== null,
      login,
      logout,
    }),
    [user, isLoading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth 必须在 AuthProvider 内使用');
  return ctx;
}