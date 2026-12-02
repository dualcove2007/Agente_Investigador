import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search, Trash2 } from "lucide-react";
import Card from "../components/ui/Card";
import { eliminarDocumento, listarDocumentos } from "../services/documents";
import { listarEvaluaciones } from "../services/evaluations";
import { formatBytes, formatFecha } from "../utils/format";

export default function Historial() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const docs = useQuery({ queryKey: ["documentos"], queryFn: listarDocumentos });
  const evals = useQuery({ queryKey: ["evaluaciones"], queryFn: listarEvaluaciones });
  const borrar = useMutation({
    mutationFn: eliminarDocumento,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["documentos"] }); qc.invalidateQueries({ queryKey: ["evaluaciones"] }); },
  });

  const filas = (docs.data ?? []).filter((d) => d.nombre_archivo.toLowerCase().includes(q.toLowerCase()));

  const confirmarBorrado = (id: number, nombre: string) => {
    if (window.confirm(`¿Eliminar «${nombre}»? Se borrarán el archivo y sus resultados. Esta acción no se puede deshacer.`)) borrar.mutate(id);
  };

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Historial</h1>
        <p className="mt-1 text-slate-600">Tus documentos y evaluaciones.</p>
      </header>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Documentos</h2>
        <div className="relative max-w-sm">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar documento…"
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100" />
        </div>
        {borrar.isError && <p role="alert" className="text-sm text-red-600">{borrar.error.message}</p>}
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="px-4 py-3">Documento</th><th className="px-4 py-3">Fecha</th><th className="px-4 py-3">Páginas</th><th className="px-4 py-3">Tamaño</th><th className="px-4 py-3" /></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filas.map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-3 font-medium">
                    {d.nombre_archivo}
                    {d.requiere_ocr && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-700">OCR</span>}
                  </td>
                  <td className="px-4 py-3 text-slate-500">{formatFecha(d.fecha_carga)}</td>
                  <td className="px-4 py-3">{d.num_paginas}</td>
                  <td className="px-4 py-3">{formatBytes(d.tamano_bytes)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right">
                    <Link to={`/documentos/${d.id}`} className="text-brand-600 hover:underline">Ver</Link>
                    <button onClick={() => confirmarBorrado(d.id, d.nombre_archivo)} aria-label={`Eliminar ${d.nombre_archivo}`} className="ml-3 align-middle text-slate-400 hover:text-red-600"><Trash2 className="inline h-4 w-4" /></button>
                  </td>
                </tr>
              ))}
              {docs.isLoading && <tr><td colSpan={5} className="px-4 py-6 text-center text-slate-500">Cargando…</td></tr>}
              {docs.data && filas.length === 0 && <tr><td colSpan={5} className="px-4 py-6 text-center text-slate-500">{docs.data.length === 0 ? "Aún no has subido documentos." : "Sin resultados."}</td></tr>}
            </tbody>
          </table>
        </Card>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Evaluaciones</h2>
        <Card>
          {evals.data && evals.data.length > 0 ? (
            <ul className="divide-y divide-slate-100 text-sm">
              {evals.data.map((e) => (
                <li key={e.id} className="flex items-center justify-between gap-4 py-2">
                  <Link to={`/evaluaciones/${e.id}`} className="truncate text-brand-600 hover:underline">{e.documento_nombre}</Link>
                  <span className="shrink-0 text-slate-500">
                    {e.estado === "completada" ? `${e.calificacion_general?.toFixed(1)} / ${e.escala_max}` : e.estado === "procesando" ? "Evaluando…" : "Con error"}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">
              Todavía no hay evaluaciones.{" "}
              <Link to="/nueva-evaluacion" className="font-medium text-brand-600 hover:underline">Crea la primera</Link>.
            </p>
          )}
        </Card>
      </section>
    </div>
  );
}
