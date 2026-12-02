import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Trash2 } from "lucide-react";
import Card from "../components/ui/Card";
import Collapsible from "../components/ui/Collapsible";
import { eliminarDocumento, getChunks, getDocumento } from "../services/documents";
import { formatBytes, formatFecha } from "../utils/format";

const PAGINA = 15;

export default function DocumentoDetalle() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [visibles, setVisibles] = useState(PAGINA);

  const doc = useQuery({ queryKey: ["documentos", id], queryFn: () => getDocumento(id), enabled: Number.isFinite(id) });
  const chunks = useQuery({ queryKey: ["documentos", id, "chunks"], queryFn: () => getChunks(id), enabled: doc.isSuccess });
  const borrar = useMutation({
    mutationFn: () => eliminarDocumento(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["documentos"] }); navigate("/historial"); },
  });

  if (doc.isLoading) return <p className="text-slate-500">Cargando…</p>;
  if (doc.isError || !doc.data) {
    return <p>Documento no encontrado. <Link to="/historial" className="text-brand-600 underline">Volver al historial</Link></p>;
  }
  const d = doc.data;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link to="/historial" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800"><ArrowLeft className="h-4 w-4" /> Historial</Link>

      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="truncate text-xl font-bold tracking-tight">{d.nombre_archivo}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {formatFecha(d.fecha_carga)} · {d.num_paginas} páginas · {formatBytes(d.tamano_bytes)} · {d.num_chunks} fragmentos
          </p>
        </div>
        <button onClick={() => window.confirm("¿Eliminar este documento y sus resultados?") && borrar.mutate()}
          className="flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50">
          <Trash2 className="h-4 w-4" /> Eliminar
        </button>
      </header>

      {d.requiere_ocr && <p className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-700">Se aplicó OCR a páginas escaneadas: puede haber errores de lectura.</p>}
      {d.advertencias.map((a) => <p key={a} className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-700">{a}</p>)}

      <Card title="Secciones detectadas">
        {d.secciones.length === 0 ? (
          <p className="text-sm text-slate-500">No se detectaron secciones. La detección usa el tamaño y estilo de la letra; la IA la validará en la Fase 5.</p>
        ) : (
          <ul className="space-y-1 text-sm">
            {d.secciones.map((s, i) => (
              <li key={`${s.page}-${i}`} className="flex justify-between gap-4" style={{ paddingLeft: `${(s.level - 1) * 16}px` }}>
                <span className={s.level === 1 ? "font-medium" : ""}>{s.title}</span>
                <span className="shrink-0 text-xs text-slate-500">pág. {s.page}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <section className="space-y-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Texto extraído</h2>
        {chunks.isLoading && <p className="text-sm text-slate-500">Cargando fragmentos…</p>}
        {chunks.data?.slice(0, visibles).map((c) => (
          <Collapsible key={c.indice} header={
            <div className="flex items-center justify-between gap-3 text-sm">
              <span className="font-medium">{c.seccion ?? "Sin sección"}</span>
              <span className="shrink-0 text-xs text-slate-500">pág. {c.pagina_inicio === c.pagina_fin ? c.pagina_inicio : `${c.pagina_inicio}–${c.pagina_fin}`}</span>
            </div>}>
            <p className="whitespace-pre-wrap text-slate-700">{c.texto}</p>
          </Collapsible>
        ))}
        {chunks.data && chunks.data.length > visibles && (
          <button onClick={() => setVisibles(visibles + PAGINA)} className="text-sm font-medium text-brand-600 hover:underline">
            Mostrar más ({chunks.data.length - visibles} restantes)
          </button>
        )}
      </section>
    </div>
  );
}
