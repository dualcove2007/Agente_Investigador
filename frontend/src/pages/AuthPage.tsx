import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../services/apiClient";
import ThemeToggle from "../components/ui/ThemeToggle";

const input =
  "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100";

export default function AuthPage({ modo }: { modo: "login" | "registro" }) {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const esRegistro = modo === "registro";

  const [nombre, setNombre] = useState("");
  const [correo, setCorreo] = useState("");
  const [contrasena, setContrasena] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (esRegistro && nombre.trim().length < 2) return setError("Escribe tu nombre.");
    if (!/^\S+@\S+\.\S+$/.test(correo)) return setError("Escribe un correo válido.");
    if (esRegistro && contrasena.length < 8) return setError("La contraseña debe tener al menos 8 caracteres.");
    if (!esRegistro && !contrasena) return setError("Escribe tu contraseña.");

    setCargando(true);
    try {
      if (esRegistro) await register(nombre.trim(), correo.trim(), contrasena);
      else await login(correo.trim(), contrasena);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ocurrió un error inesperado.");
    } finally {
      setCargando(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="absolute right-4 top-4"><ThemeToggle compact /></div>
      <div className="w-full max-w-sm space-y-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <GraduationCap className="h-10 w-10 text-brand-500" />
          <h1 className="text-2xl font-bold tracking-tight">INVESTIGADOR IA</h1>
          <p className="text-sm text-slate-500">{esRegistro ? "Crea tu cuenta" : "Inicia sesión para continuar"}</p>
        </div>

        <form onSubmit={enviar} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm" noValidate>
          {esRegistro && (
            <div>
              <label htmlFor="nombre" className="mb-1 block text-sm font-medium">Nombre</label>
              <input id="nombre" className={input} value={nombre} onChange={(e) => setNombre(e.target.value)} autoComplete="name" />
            </div>
          )}
          <div>
            <label htmlFor="correo" className="mb-1 block text-sm font-medium">Correo</label>
            <input id="correo" type="email" className={input} value={correo} onChange={(e) => setCorreo(e.target.value)} autoComplete="email" />
          </div>
          <div>
            <label htmlFor="contrasena" className="mb-1 block text-sm font-medium">Contraseña</label>
            <input id="contrasena" type="password" className={input} value={contrasena} onChange={(e) => setContrasena(e.target.value)}
              autoComplete={esRegistro ? "new-password" : "current-password"} />
            {esRegistro && <p className="mt-1 text-xs text-slate-500">Mínimo 8 caracteres.</p>}
          </div>

          {error && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

          <button type="submit" disabled={cargando}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-600 disabled:opacity-60">
            {cargando && <Loader2 className="h-4 w-4 animate-spin" />}
            {esRegistro ? "Crear cuenta" : "Entrar"}
          </button>
        </form>

        <p className="text-center text-sm text-slate-500">
          {esRegistro ? "¿Ya tienes cuenta? " : "¿No tienes cuenta? "}
          <Link to={esRegistro ? "/login" : "/registro"} className="font-medium text-brand-600 hover:underline">
            {esRegistro ? "Inicia sesión" : "Regístrate"}
          </Link>
        </p>
      </div>
    </div>
  );
}
