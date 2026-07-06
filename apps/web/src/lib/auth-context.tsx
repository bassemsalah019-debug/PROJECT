"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { api, login as loginRequest } from "./api/client";
import { tokens } from "./api/tokens";
import type { User } from "./types";

type AuthStatus = "loading" | "authed" | "anon";

interface AuthContextValue {
  user: User | null;
  status: AuthStatus;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");

  const loadMe = useCallback(async () => {
    if (!tokens.access) {
      setStatus("anon");
      return;
    }
    try {
      const me = await api.get<User>("/auth/me");
      setUser(me);
      setStatus("authed");
    } catch {
      setUser(null);
      setStatus("anon");
    }
  }, []);

  useEffect(() => {
    void loadMe();
    const onLogout = () => {
      setUser(null);
      setStatus("anon");
    };
    window.addEventListener("faultlens:logout", onLogout);
    return () => window.removeEventListener("faultlens:logout", onLogout);
  }, [loadMe]);

  const signIn = useCallback(async (email: string, password: string) => {
    const t = await loginRequest(email, password);
    tokens.set(t.access_token, t.refresh_token);
    const me = await api.get<User>("/auth/me");
    setUser(me);
    setStatus("authed");
  }, []);

  const signOut = useCallback(() => {
    tokens.clear();
    setUser(null);
    setStatus("anon");
  }, []);

  return (
    <AuthContext.Provider value={{ user, status, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}
