import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  getCurrentUser,
  login as loginRequest,
  verifyOtp as verifyOtpRequest,
} from "../api";

const AuthContext = createContext(null);
const TOKEN_KEY = "dharti_auth_token";

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem(TOKEN_KEY) || "",
  );
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const current = await getCurrentUser(token);
        if (active) setUser(current);
      } catch {
        sessionStorage.removeItem(TOKEN_KEY);
        if (active) {
          setToken("");
          setUser(null);
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    restoreSession();
    return () => {
      active = false;
    };
  }, [token]);

  useEffect(() => {
    function expireSession() {
      sessionStorage.removeItem(TOKEN_KEY);
      setToken("");
      setUser(null);
      setLoading(false);
    }
    window.addEventListener("dharti-auth-expired", expireSession);
    return () => window.removeEventListener("dharti-auth-expired", expireSession);
  }, []);

  async function login(phone, password) {
    const response = await loginRequest(phone, password);
    sessionStorage.setItem(TOKEN_KEY, response.access_token);
    setToken(response.access_token);
    setUser({
      id: response.user.id,
      name: response.user.name,
      role: response.user.role,
      operator_id: response.user.operator_id || null,
    });
    return response;
  }

  async function loginWithOtp(mobile, code) {
    const response = await verifyOtpRequest(mobile, code);
    sessionStorage.setItem(TOKEN_KEY, response.access_token);
    setToken(response.access_token);
    setUser({
      id: response.user.id,
      name: response.user.name,
      role: response.user.role,
      operator_id: response.user.operator_id || null,
    });
    return response;
  }

  function logout() {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken("");
    setUser(null);
  }

  const value = useMemo(
    () => ({
      token,
      user,
      loading,
      login,
      loginWithOtp,
      logout,
      isAuthenticated: Boolean(token && user),
    }),
    [token, user, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
