import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { ACCESS_KEY, REFRESH_KEY } from "../../api/client";
import { endpoints } from "../../api/endpoints";
import { queryClient } from "../../app/queryClient";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadMe = useCallback(async () => {
    const { data } = await api.get(endpoints.me);
    setUser(data);
    return data;
  }, []);

  useEffect(() => {
    const access = localStorage.getItem(ACCESS_KEY);
    if (!access) {
      setLoading(false);
      return;
    }
    loadMe()
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, [loadMe]);

  useEffect(() => {
    const handler = () => {
      setUser(null);
      queryClient.clear();
    };
    window.addEventListener("docuflow:logout", handler);
    return () => window.removeEventListener("docuflow:logout", handler);
  }, []);

  const login = useCallback(
    async (username, password) => {
      const { data } = await api.post(endpoints.token, { username, password });
      localStorage.setItem(ACCESS_KEY, data.access);
      localStorage.setItem(REFRESH_KEY, data.refresh);
      return loadMe();
    },
    [loadMe]
  );

  const logout = useCallback(async () => {
    const refresh = localStorage.getItem(REFRESH_KEY);
    try {
      if (refresh) {
        await api.post(endpoints.tokenBlacklist, { refresh });
      }
    } catch {
      // local session is cleared regardless of blacklist result
    }
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    setUser(null);
    queryClient.clear();
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, logout, refreshUser: loadMe }),
    [user, loading, login, logout, loadMe]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
