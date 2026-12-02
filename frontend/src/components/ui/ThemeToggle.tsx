import { Moon, Sun } from "lucide-react";
import { useTheme } from "../../hooks/useTheme";

export default function ThemeToggle({ compact = false }: { compact?: boolean }) {
  const { theme, toggle } = useTheme();
  const oscuro = theme === "dark";
  const Icon = oscuro ? Sun : Moon;
  return (
    <button
      onClick={toggle}
      aria-label={oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
      className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100"
    >
      <Icon className="h-4 w-4" />
      {!compact && (oscuro ? "Modo claro" : "Modo oscuro")}
    </button>
  );
}
