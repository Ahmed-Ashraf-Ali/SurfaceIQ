import { createContext, useCallback, useEffect, useState } from "react";

import { fetchCurrentUser, loginUser } from "../api/auth";
import {
  clearAuthToken,
  getAuthToken,
  onUnauthorized,
  setAuthToken,
} from "../api/client";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authStatus, setAuthStatus] = useState(() =>
    getAuthToken() ? "loading" : "unauthenticated",
  );

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      setAuthStatus("unauthenticated");
      return undefined;
    }

    const controller = new AbortController();

    fetchCurrentUser({ signal: controller.signal })
      .then((profile) => {
        if (profile) {
          setUser(profile);
          setAuthStatus("authenticated");
        } else {
          clearAuthToken();
          setUser(null);
          setAuthStatus("unauthenticated");
        }
      })
      .catch((error) => {
        if (error?.name === "AbortError") {
          return;
        }
        clearAuthToken();
        setUser(null);
        setAuthStatus("unauthenticated");
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    return onUnauthorized(() => {
      clearAuthToken();
      setUser(null);
      setAuthStatus("unauthenticated");
    });
  }, []);

  const login = useCallback(async (username, password) => {
    const payload = await loginUser(username, password);
    setAuthToken(payload.access_token);
    setUser(payload.user);
    setAuthStatus("authenticated");
    return payload.user;
  }, []);

  const logout = useCallback(() => {
    clearAuthToken();
    setUser(null);
    setAuthStatus("unauthenticated");
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        authStatus,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
