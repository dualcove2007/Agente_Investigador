import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import * as authApi from "../services/auth";
import { tokenStore } from "../services/apiClient";
import type { TokenOut, User } from "../types/api";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (correo: string, contrasena: string) => Promise<void>;
  register: (nombre: string, correo: string, contrasena: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(() => !!tokenStore.get());

  // Al abrir la página: si hay token guardado, se comprueba con el backend
  useEffect(() => {
    if (!tokenStore.get()) return;
    authApi.getMe()
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false));
  }, []);

  const logout = useCallback(() => {
    tokenStore.clear();
    setUser(null);
    queryClient.clear(); // que no queden datos de la sesión anterior
  }, [queryClient]);

  // El cliente HTTP avisa cuando el token expira o deja de ser válido
  useEffect(() => {
    window.addEventListener("auth:expired", logout);
    return () => window.removeEventListener("auth:expired", logout);
  }, [logout]);

  const abrirSesion = useCallback((r: TokenOut) => {
    queryClient.clear();
    tokenStore.set(r.access_token);
    setUser(r.usuario);
  }, [queryClient]);

  const value = useMemo<AuthState>(() => ({
    user,
    loading,
    login: async (c, p) => abrirSesion(await authApi.login(c, p)),
    register: async (n, c, p) => abrirSesion(await authApi.registrar(n, c, p)),
    logout,
  }), [user, loading, abrirSesion, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return ctx;
}
