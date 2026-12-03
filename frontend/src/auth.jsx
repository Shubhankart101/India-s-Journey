import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api } from './api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children, initialUser = null }) {
  const [user, setUser] = useState(initialUser);
  const [ready, setReady] = useState(Boolean(initialUser));
  // Only a confirmed empty provider list opens the site; a failed lookup keeps the gate closed.
  const [signInConfigured, setSignInConfigured] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const data = await api.me();
      setUser(data?.authenticated && data?.user ? data.user : null);
      if (!data?.authenticated) {
        const providers = await api.providers().catch(() => null);
        setSignInConfigured(!(Array.isArray(providers) && providers.length === 0));
      }
    } catch {
      setUser(null);
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // ignore
    }
    setUser(null);
    setReady(true);
  }, []);

  const value = useMemo(() => ({ user, ready, signInConfigured, logout, refresh }), [user, ready, signInConfigured, logout, refresh]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => {
  const value = useContext(AuthContext);
  if (!value) {
    // Graceful fallback if rendered outside AuthProvider in isolated tests
    return { user: null, ready: true, signInConfigured: true, logout: async () => {}, refresh: async () => {} };
  }
  return value;
};