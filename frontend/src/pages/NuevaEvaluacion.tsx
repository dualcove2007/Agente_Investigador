import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2 } from "lucide-react";
import FileDropzone from "../components/upload/FileDropzone";
import Card from "../components/ui/Card";
import { subirDocumento } from "../services/documents";
import { crearEvaluacion } from "../services/evaluations";
import { listarRubricas } from "../services/rubrics";
import { ApiError } from "../services/apiClient";
import type { Documento, EvaluacionResumen } from "../types/api";
import { formatBytes } from "../utils/format";

export default function NuevaEvaluacion() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [doc, setDoc] = useState<File | null>(null);
  const [rubricaId, setRubricaId] = useState("");
  const [instrucciones, setInstrucciones] = useState("");
  const [progreso, setProgreso] = useState(0);
  const rubricas = useQuery({ queryKey: ["rubricas"], queryFn: listarRubricas });

  const subida = useMutation<Documento, ApiError, File>({
    mutationFn: (f) => { setProgreso(0); return subirDocumento(f, setProgreso); },
    onSuccess: (d) => { qc.invalidateQueries({ queryKey: ["documentos"] }); evaluar.mutate(d.id); },
  });

  const evaluar = useMutation<EvaluacionResumen, ApiError, number>({
    mutationFn: (documentoId) => crearEvaluacion({
      documento_id: documentoId,
      rubrica_id: rubricaId ? Number(rubricaId) : null,
      instrucciones: instrucciones.trim() || null,
    }),
    onSuccess: (ev) => { qc.invalidateQueries({ queryKey: ["evaluaciones"] }); navigate(`/evaluaciones/${ev.id}`); },
  });

  const reiniciar = () => { subida.reset(); evaluar.reset(); setDoc(null); setProgreso(0); };
  const procesando = subida.isPending && progreso >= 100;

  if (subida.isSuccess) {
    const d = subida.data;
    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <Card className="space-y-4">
          <div className="flex items-center gap-2 text-emerald-600"><CheckCircle2 className="h-5 w-5" /><h1 className="text-lg font-semibold">Documento procesado</h1></div>
          <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            <div className="col-span-2"><dt className="text-slate-500">Archivo</dt><dd className="truncate font-medium">{d.nombre_archivo}</dd></div>
            <div><dt className="text-slate-500">Páginas</dt><dd className="font-medium">{d.num_paginas}</dd></div>
            <div><dt className="text-slate-500">Tamaño</dt><dd className="font-medium">{formatBytes(d.tamano_bytes)}</dd></div>
          </dl>
          {d.requiere_ocr && <p className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-700">Se aplicó OCR a páginas escaneadas. Revisa que el texto se haya leído bien.</p>}
          {d.advertencias.map((a) => <p key={a} className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-700">{a}</p>)}
          {evaluar.isPending && <p className="flex items-center gap-2 text-sm text-slate-600" aria-live="polite"><Loader2 className="h-4 w-4 animate-spin" />Iniciando la evaluación con IA…</p>}
          {evaluar.isError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{evaluar.error.message}</p>}
          <div className="flex flex-wrap gap-3">
            {evaluar.isError && <button onClick={() => evaluar.mutate(d.id)} className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600">Reintentar evaluación</button>}
            <Link to={`/documentos/${d.id}`} className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600">Ver texto y secciones extraídas</Link>
            <button onClick={reiniciar} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-50">Subir otro documento</button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Nueva evaluación</h1>
        <p className="mt-1 text-slate-600">Sube tu documento y elige la rúbrica con la que quieres evaluarlo.</p>
      </header>

      <Card className="space-y-6">
        <FileDropzone titulo="Documento a evaluar (obligatorio)" ayuda="Solo PDF, máximo 25 MB" file={doc} onChange={(f) => { subida.reset(); setDoc(f); }} />

        <div>
          <label htmlFor="rubrica" className="mb-2 block text-sm font-medium">Rúbrica (opcional)</label>
          <select id="rubrica" value={rubricaId} onChange={(e) => setRubricaId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100">
            <option value="">Sin rúbrica</option>
            {rubricas.data?.map((r) => <option key={r.id} value={r.id}>{r.nombre}</option>)}
          </select>
          <p className="mt-1 text-xs text-slate-500">
            {rubricas.data?.length === 0 ? <>Aún no tienes rúbricas. <Link to="/rubricas" className="font-medium text-brand-600 hover:underline">Crea una</Link>.</> : "Si no eliges una, se usa una rúbrica estándar (escala 0–5)."}
          </p>
        </div>

        <div>
          <label htmlFor="instr" className="mb-2 block text-sm font-medium">Instrucciones adicionales (opcional)</label>
          <textarea id="instr" rows={3} value={instrucciones} onChange={(e) => setInstrucciones(e.target.value)}
            placeholder="Ej.: Es un anteproyecto; el trabajo de campo aún no se ha realizado."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100" />
          <p className="mt-1 text-xs text-slate-500">El agente las tendrá en cuenta como contexto al evaluar.</p>
        </div>

        {subida.isError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{subida.error.message}</p>}

        {subida.isPending && (
          <div className="space-y-2" aria-live="polite">
            <div className="h-2 w-full rounded-full bg-slate-100"><div className="h-2 rounded-full bg-brand-500 transition-all" style={{ width: `${progreso}%` }} /></div>
            <p className="flex items-center gap-2 text-sm text-slate-600">
              <Loader2 className="h-4 w-4 animate-spin" />
              {procesando ? "Leyendo el documento (si está escaneado puede tardar)…" : `Subiendo… ${progreso}%`}
            </p>
          </div>
        )}

        <button disabled={!doc || subida.isPending} onClick={() => doc && subida.mutate(doc)}
          className="rounded-lg bg-brand-500 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50">
          Subir y evaluar con IA
        </button>
      </Card>
    </div>
  );
}
