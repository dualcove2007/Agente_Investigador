const API_URL = import.meta.env.VITE_API_URL || "";
const BASE_URL = `${API_URL.replace(/\/$/, "")}/api/v1`;
const TOKEN_KEY = "token";

export const tokenStore = {
  get(): string | null {
    try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
  },
  set(t: string) {
    try { localStorage.setItem(TOKEN_KEY, t); } catch { /* ignorar */ }
  },
  clear() {
    try { localStorage.removeItem(TOKEN_KEY); } catch { /* ignorar */ }
  },
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** Convierte el error del backend (FastAPI) en un mensaje legible. */
function mensaje(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((e) => String((e as { msg?: string }).msg ?? "Dato inválido").replace(/^Value error, /, ""))
      .join(" ");
  }
  return `Error ${status} del servidor.`;
}

function sesionExpirada(status: number, tenia_token: boolean) {
  if (status === 401 && tenia_token) {
    tokenStore.clear();
    window.dispatchEvent(new Event("auth:expired"));
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const token = tokenStore.get();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "No se pudo conectar con el servidor. ¿Está encendido el backend?");
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    sesionExpirada(res.status, !!token);
    throw new ApiError(res.status, mensaje(res.status, data));
  }
  return data as T;
}

export const apiGet = <T>(path: string) => request<T>("GET", path);
export const apiPost = <T>(path: string, body?: unknown) => request<T>("POST", path, body ?? {});
export const apiPut = <T>(path: string, body: unknown) => request<T>("PUT", path, body);
export const apiDelete = (path: string) => request<void>("DELETE", path);

/** Descarga un archivo (con sesión) y lo guarda en el navegador. */
export async function apiDownload(path: string, nombreArchivo: string): Promise<void> {
  const token = tokenStore.get();
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  } catch {
    throw new ApiError(0, "No se pudo conectar con el servidor. ¿Está encendido el backend?");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    sesionExpirada(res.status, !!token);
    throw new ApiError(res.status, mensaje(res.status, data));
  }
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = nombreArchivo;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Sube un archivo con progreso (fetch no permite medir el envío; XHR sí). */
export function apiUpload<T>(path: string, file: File, onProgress?: (pct: number) => void): Promise<T> {
  return new Promise((resolve, reject) => {
    const token = tokenStore.get();
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE_URL}${path}`);
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data: unknown = null;
      try { data = JSON.parse(xhr.responseText); } catch { /* sin cuerpo JSON */ }
      if (xhr.status >= 200 && xhr.status < 300) return resolve(data as T);
      sesionExpirada(xhr.status, !!token);
      reject(new ApiError(xhr.status, mensaje(xhr.status, data)));
    };
    xhr.onerror = () => reject(new ApiError(0, "No se pudo conectar con el servidor. ¿Está encendido el backend?"));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}
