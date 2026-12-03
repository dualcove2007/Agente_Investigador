import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { FileDown, Loader2, MessageSquare } from "lucide-react";
import { adaptarEvaluacion, descargarInformePdf, getEvaluacion } from "../services/evaluations";
import { calcularNota, fmt } from "../utils/scoring";
import Card from "../components/ui/Card";
import Collapsible from "../components/ui/Collapsible";
import Disclaimer from "../components/ui/Disclaimer";
import { PriorityBadge, StatusBadge2 } from "../components/ui/Badges";
import ScoreRing from "../components/charts/ScoreRing";
import SubscoresChart from "../components/charts/SubscoresChart";
import type { Evaluation, Priority } from "../types/evaluation";

const TABS = ["Resumen", "Rúbrica", "APA 7", "Recomendaciones", "Plan de mejora"] as const;
const ORDEN: Priority[] = ["Crítica", "Alta", "Media", "Baja"];

const Lista = ({ items, color }: { items: string[]; color: string }) => (
  <ul className="space-y-1.5 text-sm">
    {items.map((t) => (<li key={t} className="flex gap-2"><span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${color}`} />{t}</li>))}
  </ul>
);

const Campo = ({ t, children }: { t: string; children: string }) =>
  children ? <p><span className="font-semibold">{t}: </span>{children}</p> : null;

export default function Resultados() {
  const { id = "" } = useParams();
  const q = useQuery({
    queryKey: ["evaluacion", id],
    queryFn: () => getEvaluacion(Number(id)),
    refetchInterval: (query) => (query.state.data?.estado === "procesando" ? 3000 : false),
  });
  const volver = <Link to="/historial" className="text-brand-600 underline">Volver al historial</Link>;

  if (q.isLoading) return <p className="text-slate-500">Cargando…</p>;
  if (q.isError) return <p role="alert">{q.error.message} {volver}</p>;
  const d = q.data!;
  if (d.estado === "procesando") {
    return (
      <Card className="mx-auto max-w-xl space-y-2 text-center" >
        <Loader2 className="mx-auto h-6 w-6 animate-spin text-brand-500" />
        <h1 className="font-semibold">Evaluando «{d.documento_nombre}»…</h1>
        <p className="text-sm text-slate-500">El agente revisa cada criterio, APA, metodología y redacción. Puede tardar unos minutos; esta página se actualiza sola.</p>
      </Card>
    );
  }
  if (d.estado !== "completada") {
    return (
      <Card className="mx-auto max-w-xl space-y-2">
        <h1 className="font-semibold text-red-700">La evaluación no se pudo completar</h1>
        <p className="text-sm text-slate-600">{d.error ?? "Ocurrió un error."}</p>
        <p className="text-sm"><Link to="/nueva-evaluacion" className="text-brand-600 underline">Intentar de nuevo</Link> · {volver}</p>
      </Card>
    );
  }
  return <Informe ev={adaptarEvaluacion(d)} />;
}

function Informe({ ev }: { ev: Evaluation }) {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Resumen");
  const [filtro, setFiltro] = useState<Priority | "Todas">("Todas");
  const [generandoPdf, setGenerandoPdf] = useState(false);
  const [errorPdf, setErrorPdf] = useState("");

  const descargarPdf = async () => {
    setGenerandoPdf(true);
    setErrorPdf("");
    try {
      await descargarInformePdf(Number(ev.id), ev.documento);
    } catch (e) {
      setErrorPdf(e instanceof Error ? e.message : "No se pudo generar el informe.");
    } finally {
      setGenerandoPdf(false);
    }
  };

  const { nota, porcentaje } = calcularNota(ev.criterios, ev.escala.max);
  const recs = [...ev.recomendaciones].sort((a, b) => ORDEN.indexOf(a.prioridad) - ORDEN.indexOf(b.prioridad));

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-wrap items-center gap-6">
        <ScoreRing value={porcentaje} label={`${fmt(nota)}/${ev.escala.max}`} />
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold tracking-tight">{ev.documento}</h1>
          <p className="mt-1 text-sm text-slate-500">Evaluado el {ev.fecha}</p>
          <p className="mt-2 text-sm text-slate-700">{ev.observaciones}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Link to={`/asesoria/${ev.id}`} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50">
              <MessageSquare className="h-4 w-4" /> Consultar al asesor
            </Link>
            <button type="button" onClick={descargarPdf} disabled={generandoPdf}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-500 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-brand-600 disabled:opacity-60">
              {generandoPdf ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileDown className="h-4 w-4" />}
              {generandoPdf ? "Generando informe…" : "Descargar informe PDF"}
            </button>
          </div>
          {errorPdf && <p role="alert" className="mt-2 text-sm text-red-600">{errorPdf}</p>}
        </div>
      </header>

      <Disclaimer demo={false} />

      <nav className="flex gap-1 overflow-x-auto border-b border-slate-200">
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`whitespace-nowrap border-b-2 px-4 py-2 text-sm font-medium transition-colors ${tab === t ? "border-brand-500 text-brand-700" : "border-transparent text-slate-500 hover:text-slate-800"}`}>
            {t}
          </button>
        ))}
      </nav>

      {tab === "Resumen" && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card title="Calificación por área" className="md:col-span-2"><SubscoresChart s={ev.subnotas} /></Card>
          <Card title="Fortalezas"><Lista items={ev.fortalezas} color="bg-emerald-500" /></Card>
          <Card title="Debilidades"><Lista items={ev.debilidades} color="bg-red-500" /></Card>
          <Card title="Elementos faltantes" className="md:col-span-2"><Lista items={ev.faltantes} color="bg-amber-500" /></Card>
        </div>
      )}

      {tab === "Rúbrica" && (
        <div className="space-y-2">
          {ev.criterios.map((c) => {
            const pct = (c.puntuacion / c.maximo) * 100;
            return (
              <Collapsible key={c.id} header={
                <div>
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <span className="font-medium">{c.nombre} <span className="text-xs font-normal text-slate-400">({c.ponderacion}%)</span></span>
                    <span className="text-slate-600">{c.confianza === "baja" && <span className="mr-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">Confianza baja</span>}{c.puntuacion}/{c.maximo}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-slate-100"><div className="h-1.5 rounded-full bg-brand-500" style={{ width: `${pct}%` }} /></div>
                </div>}>
                <Campo t="Justificación de la nota">{c.descripcion}</Campo>
                {c.fortalezas.length > 0 && <div><p className="font-semibold">Fortalezas</p><Lista items={c.fortalezas} color="bg-emerald-500" /></div>}
                {c.debilidades.length > 0 && <div><p className="font-semibold">Debilidades</p><Lista items={c.debilidades} color="bg-red-500" /></div>}
                <Campo t="Evidencia">{c.evidencia}</Campo>
                <Campo t="Cómo mejorar">{c.mejora}</Campo>
              </Collapsible>
            );
          })}
        </div>
      )}

      {tab === "APA 7" && (
        <Card>
          {ev.apa.length === 0 ? <p className="text-sm text-slate-500">Sin hallazgos APA registrados.</p> : (
            <ul className="divide-y divide-slate-100">
              {ev.apa.map((a) => (
                <li key={a.id} className="flex flex-wrap items-start gap-3 py-3 text-sm">
                  <StatusBadge2 s={a.estado} />
                  <span className="font-medium">{a.categoria}</span>
                  <span className="flex-1 text-slate-600">{a.descripcion}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      {tab === "Recomendaciones" && (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            {(["Todas", ...ORDEN] as const).map((f) => (
              <button key={f} onClick={() => setFiltro(f)}
                className={`rounded-full border px-3 py-1 text-xs font-medium ${filtro === f ? "border-brand-500 bg-brand-50 text-brand-700" : "border-slate-300 bg-white text-slate-600"}`}>{f}</button>
            ))}
          </div>
          {recs.filter((r) => filtro === "Todas" || r.prioridad === filtro).map((r) => (
            <Collapsible key={r.id} header={<div className="flex items-center gap-3"><PriorityBadge p={r.prioridad} /><span className="text-sm font-medium">{r.problema}</span></div>}>
              <Campo t="Evidencia">{r.evidencia}</Campo>
              <Campo t="Explicación académica">{r.explicacion}</Campo>
              <Campo t="Solución propuesta">{r.solucion}</Campo>
              <div className="rounded-lg bg-slate-50 p-3"><p className="mb-1 font-semibold">Ejemplo de mejora</p><p className="text-slate-700">{r.ejemplo}</p></div>
            </Collapsible>
          ))}
        </div>
      )}

      {tab === "Plan de mejora" && (
        <Card>
          <ol className="space-y-4">
            {recs.map((r, i) => (
              <li key={r.id} className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-700">{i + 1}</span>
                <div className="text-sm"><div className="flex items-center gap-2"><PriorityBadge p={r.prioridad} /><span className="text-slate-500">{r.categoria}</span></div><p className="mt-1">{r.solucion}</p></div>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
