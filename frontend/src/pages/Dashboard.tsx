import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { FileText, ListChecks, Loader2, ClipboardCheck } from "lucide-react";
import { getHealth } from "../services/health";
import { listarDocumentos } from "../services/documents";
import { listarRubricas } from "../services/rubrics";
import { listarEvaluaciones } from "../services/evaluations";
import { useAuth } from "../context/AuthContext";
import StatusBadge from "../components/ui/StatusBadge";
import Card from "../components/ui/Card";
import { formatFecha } from "../utils/format";

function Stat({ icon: Icon, valor, etiqueta }: { icon: typeof FileText; valor: number | string; etiqueta: string }) {
  return (
    <Card>
      <div className="flex items-center gap-3">
        <Icon className="h-8 w-8 text-brand-500" />
        <div><p className="text-2xl font-bold">{valor}</p><p className="text-sm text-slate-500">{etiqueta}</p></div>
      </div>
    </Card>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth });
  const docs = useQuery({ queryKey: ["documentos"], queryFn: listarDocumentos });
  const rubricas = useQuery({ queryKey: ["rubricas"], queryFn: listarRubricas });
  const evals = useQuery({ queryKey: ["evaluaciones"], queryFn: listarEvaluaciones });

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Hola, {user?.nombre.split(" ")[0]}</h1>
        <p className="mt-1 text-slate-600">Agente inteligente que evalúa y asesora trabajos de investigación universitaria.</p>
      </header>

      <Link to="/nueva-evaluacion" className="inline-block rounded-lg bg-brand-500 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-600">
        Iniciar nueva evaluación
      </Link>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat icon={FileText} valor={docs.data?.length ?? "–"} etiqueta="Documentos subidos" />
        <Stat icon={ListChecks} valor={rubricas.data?.length ?? "–"} etiqueta="Rúbricas guardadas" />
        <Stat icon={ClipboardCheck} valor={evals.data?.length ?? "–"} etiqueta="Evaluaciones realizadas" />
      </div>

      <Card title="Últimos documentos">
        {docs.isLoading && <Loader2 className="h-4 w-4 animate-spin text-slate-400" />}
        {docs.data && docs.data.length === 0 && (
          <p className="text-sm text-slate-500">
            Aún no has subido documentos. <Link to="/nueva-evaluacion" className="font-medium text-brand-600 hover:underline">Sube el primero</Link>.
          </p>
        )}
        {docs.data && docs.data.length > 0 && (
          <ul className="divide-y divide-slate-100">
            {docs.data.slice(0, 5).map((d) => (
              <li key={d.id}>
                <Link to={`/documentos/${d.id}`} className="flex items-center justify-between gap-4 py-3 hover:text-brand-600">
                  <span className="truncate text-sm font-medium">{d.nombre_archivo}</span>
                  <span className="shrink-0 text-xs text-slate-500">{formatFecha(d.fecha_carga)}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Estado del sistema</h2>
        {health.isError && <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">No se pudo conectar con el backend. ¿Está corriendo en el puerto 8000?</p>}
        {health.data && (
          <div className="grid gap-3 sm:grid-cols-3">
            <StatusBadge label="API" ok={true} />
            <StatusBadge label="PostgreSQL" ok={health.data.database} />
            <StatusBadge label="Redis" ok={health.data.redis} />
          </div>
        )}
      </section>
    </div>
  );
}
