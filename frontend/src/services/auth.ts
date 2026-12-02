import { apiGet, apiPost } from "./apiClient";
import type { TokenOut, User } from "../types/api";

export const login = (correo: string, contrasena: string) =>
  apiPost<TokenOut>("/auth/login", { correo, contrasena });
export const registrar = (nombre: string, correo: string, contrasena: string) =>
  apiPost<TokenOut>("/auth/register", { nombre, correo, contrasena });
export const getMe = () => apiGet<User>("/auth/me");
