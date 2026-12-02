import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileUp, Pencil, Plus, Trash2 } from "lucide-react";
import Card from "../components/ui/Card";
import RubricForm from "../components/rubric/RubricForm";
import { actualizarRubrica, crearRubrica, eliminarRubrica, importarRubricaPdf, listarRubricas } from "../services/rubrics";
import type { Rubrica, RubricaIn, RubricaImportada } from "../types/api";

export default function Rubricas() {
  const qc = useQueryClient();
  const [modo, setModo] = useState<"lista" | "nueva" | number>("lista"); // number = id en edición
  const [borrador, setBorrador] = useState<RubricaIn | undefined>();
  const [archivo, setArchivo] = useState<File | null>(null);
  const [avisosImportacion, setAvisosImportacion] = useState<string[]>([]);
  const importar = useMutation<RubricaImportada, Error, File>({ mutationFn: importarRubricaPdf, onSuccess: (r) => { setBorrador({ nombre: r.nombre, descripcion: r.descripcion, escala_min: r.escala_min, escala_max: r.escala_max, criterios: r.criterios }); setAvisosImportacion(r.advertencias); setModo("nueva"); }, });
  const rubricas = useQuery({ queryKey: ["rubricas"], queryFn: listarRubricas });

  const alTerminar = () => { qc.invalidateQueries({ queryKey: ["rubricas"] }); setModo("lista"); setBorrador(undefined); setAvisosImportacion([]); setArchivo(null); importar.reset(); };
  const guardar = useMutation({
    mutationFn: (data: RubricaIn) => (typeof modo === "number" ? actualizarRubrica(modo, data) : crearRubrica(data)),
    onSuccess: alTerminar,
  });
  const borrar = useMutation({ mutationFn: eliminarRubrica, onSuccess: () => qc.invalidateQueries({ queryKey: ["rubricas"] }) });

  const enEdicion: Rubrica | undefined = typeof modo === "number" ? rubricas.data?.find((r) => r.id === modo) : undefined;
  const inicial = enEdicion ?? (modo === "nueva" ? borrador : undefined);

  if (modo !== "lista") {
    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <h1 className="text-2xl font-bold tracking-tight">{enEdicion ? "Editar rúbrica" : "Nueva rúbrica"}</h1>
        <Card>
          {avisosImportacion.length > 0 && <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800"><p className="mb-1 font-semibold">Observaciones de la extracción</p><ul className="list-disc pl-5">{avisosImportacion.map((a, i) => <li key={i}>{a}</li>)}</ul></div>}
          <RubricForm key={`${String(modo)}-${borrador?.nombre ?? ""}`} inicial={inicial} guardando={guardar.isPending} error={guardar.isError ? guardar.error.message : null}
            onGuardar={(d) => guardar.mutate(d)} onCancelar={() => { guardar.reset(); setBorrador(undefined); setAvisosImportacion([]); setModo("lista"); }} />
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Rúbricas</h1>
          <p className="mt-1 text-slate-600">Criterios y ponderaciones con los que se calificará tu trabajo.</p>
        </div>
        <button onClick={() => { guardar.reset(); setBorrador(undefined); setAvisosImportacion([]); setModo("nueva"); }} className="flex items-center gap-2 rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600">
          <Plus className="h-4 w-4" /> Nueva rúbrica
        </button>
      </header>

      {borrar.isError && <p role="alert" className="text-sm text-red-600">{borrar.error.message}</p>}
      {rubricas.isLoading && <p className="text-sm text-slate-500">Cargando…</p>}
      {rubricas.data?.length === 0 && <Card><p className="text-sm text-slate-500">Aún no tienes rúbricas. Crea una para usarla en tus evaluaciones.</p></Card>}

      <Card className="space-y-3">
        <div className="flex items-center gap-2 font-semibold"><FileUp className="h-5 w-5 text-brand-600" /> Importar rúbrica desde PDF</div>
        <p className="text-sm text-slate-600">Adjunta la rúbrica. La IA extraerá los criterios y abrirá un formulario para que revises y corrijas la información antes de guardarla.</p>
        <div className="flex flex-wrap items-center gap-3">
          <input type="file" accept="application/pdf,.pdf" onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} className="block max-w-full text-sm" />
          <button disabled={!archivo || importar.isPending} onClick={() => archivo && importar.mutate(archivo)} className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{importar.isPending ? "Analizando PDF…" : "Analizar rúbrica"}</button>
        </div>
        {importar.isError && <p role="alert" className="text-sm text-red-600">{importar.error.message}</p>}
        {importar.isSuccess && importar.data.advertencias.length > 0 && <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800"><p className="mb-1 font-semibold">Revisa estas observaciones:</p><ul className="list-disc pl-5">{importar.data.advertencias.map((a, i) => <li key={i}>{a}</li>)}</ul></div>}
      </Card>

      <div className="space-y-3">
        {rubricas.data?.map((r) => (
          <Card key={r.id}>
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <h2 className="font-semibold">{r.nombre}</h2>
                <p className="text-sm text-slate-500">Escala {r.escala_min}–{r.escala_max} · {r.criterios.length} criterios{r.descripcion ? ` · ${r.descripcion}` : ""}</p>
              </div>
              <div className="flex shrink-0 gap-1">
                <button onClick={() => { guardar.reset(); setModo(r.id); }} aria-label={`Editar ${r.nombre}`} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"><Pencil className="h-4 w-4" /></button>
                <button onClick={() => window.confirm(`¿Eliminar la rúbrica «${r.nombre}»?`) && borrar.mutate(r.id)} aria-label={`Eliminar ${r.nombre}`} className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4" /></button>
              </div>
            </div>
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {r.criterios.map((c) => (
                <li key={c.id} className="flex justify-between gap-4 py-1.5"><span>{c.nombre_criterio}</span><span className="shrink-0 text-slate-500">{c.ponderacion}% · máx. {c.puntuacion_maxima}</span></li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </div>
  );
}
