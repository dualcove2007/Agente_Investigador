import { NavLink, Outlet } from "react-router-dom";
import ThemeToggle from "../components/ui/ThemeToggle";
import { useAuth } from "../context/AuthContext";
import {
  FilePlus2, GraduationCap, History, LayoutDashboard, ListChecks, LogOut, MessageSquare, Settings,
} from "lucide-react";

const links = [
  { to: "/", label: "Panel principal", icon: LayoutDashboard, end: true },
  { to: "/nueva-evaluacion", label: "Nueva evaluación", icon: FilePlus2 },
  { to: "/rubricas", label: "Rúbricas", icon: ListChecks },
  { to: "/asesoria", label: "Asesoría", icon: MessageSquare },
  { to: "/historial", label: "Historial", icon: History },
  { to: "/configuracion", label: "Configuración", icon: Settings },
];

export default function MainLayout() {
  const { user, logout } = useAuth();
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="flex flex-col border-b border-slate-200 bg-white md:w-64 md:border-b-0 md:border-r">
        <div className="flex items-center gap-2 px-5 py-4">
          <GraduationCap className="h-7 w-7 text-brand-500" />
          <span className="text-lg font-semibold tracking-tight">INVESTIGADOR IA</span>
          <div className="ml-auto flex md:hidden">
            <ThemeToggle compact />
            <button onClick={logout} aria-label="Cerrar sesión" className="rounded-lg px-3 py-2 text-slate-600 hover:bg-slate-100">
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:pb-0">
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"
                }`}>
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden space-y-1 border-t border-slate-200 px-3 py-4 md:block">
          <ThemeToggle />
          <div className="px-3 pt-2">
            <p className="truncate text-sm font-medium">{user?.nombre}</p>
            <p className="truncate text-xs text-slate-500">{user?.correo}</p>
          </div>
          <button onClick={logout} className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100">
            <LogOut className="h-4 w-4" /> Cerrar sesión
          </button>
        </div>
      </aside>
      <main className="flex-1 p-6 md:p-10">
        <Outlet />
      </main>
    </div>
  );
}
