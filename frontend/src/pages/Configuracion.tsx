import { Link } from "react-router-dom";
import Card from "../components/ui/Card";
import { useLocalStorage } from "../hooks/useLocalStorage";

const sel = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100";

export default function Configuracion() {
  const [cfg, setCfg] = useLocalStorage("cfg", { escala: "0-5", rigor: "estandar", compacto: false });
  const set = (k: string, v: string | boolean) => setCfg({ ...cfg, [k]: v });

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Configuración</h1>
        <p className="mt-1 text-slate-600">Estas preferencias se guardan solo en este navegador.</p>
      </header>
      <Card title="Proveedores de inteligencia artificial">
        <p className="text-sm leading-6 text-slate-600">
          El backend utiliza un proveedor principal y puede cambiar automáticamente a los proveedores de respaldo
          cuando se alcanza un límite o uno deja de estar disponible. Esta configuración se administra en el archivo
          <code className="mx-1 rounded bg-slate-100 px-1 py-0.5">.env</code> del backend mediante
          <code className="mx-1 rounded bg-slate-100 px-1 py-0.5">LLM_PROVIDER</code> y
          <code className="mx-1 rounded bg-slate-100 px-1 py-0.5">LLM_FALLBACK_PROVIDERS</code>.
          Las claves API nunca se guardan en el navegador.
        </p>
      </Card>
      <Card title="Parámetros de evaluación">
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="mb-1 block text-sm font-medium">Escala de calificación</label>
            <select className={sel} value={cfg.escala} onChange={(e) => set("escala", e.target.value)}>
              <option value="0-5">0 a 5</option><option value="0-10">0 a 10</option><option value="0-100">0 a 100</option><option value="pct">Porcentaje</option>
            </select></div>
          <div><label className="mb-1 block text-sm font-medium">Nivel de rigor</label>
            <select className={sel} value={cfg.rigor} onChange={(e) => set("rigor", e.target.value)}>
              <option value="flexible">Flexible</option><option value="estandar">Estándar</option><option value="estricto">Estricto</option>
            </select></div>
        </div>
      </Card>
      <Card title="Preferencias de visualización">
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={cfg.compacto} onChange={(e) => set("compacto", e.target.checked)} /> Mostrar resultados en modo compacto</label>
      </Card>
      <Card title="Gestión de rúbricas"><p className="text-sm text-slate-500">Crea, edita y elimina tus rúbricas en la sección <Link to="/rubricas" className="font-medium text-brand-600 hover:underline">Rúbricas</Link>.</p></Card>
    </div>
  );
}
