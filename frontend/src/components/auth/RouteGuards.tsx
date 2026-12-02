import { Loader2 } from "lucide-react";
import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

const Cargando = () => (
  <div className="flex min-h-screen items-center justify-center">
    <Loader2 className="h-6 w-6 animate-spin text-brand-500" />
  </div>
);

/** Solo deja pasar a usuarios con sesión iniciada. */
export function ProtectedRoute() {
  const { user, loading } = useAuth();
  if (loading) return <Cargando />;
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}

/** Login y registro: si ya hay sesión, se va al panel. */
export function PublicOnlyRoute() {
  const { user, loading } = useAuth();
  if (loading) return <Cargando />;
  return user ? <Navigate to="/" replace /> : <Outlet />;
}
