import { useState, type FormEvent } from "react";
import { Plus, Trash2 } from "lucide-react";
import type { Rubrica, RubricaIn } from "../../types/api";

interface Fila { nombre: string; descripcion: string; ponderacion: string; maximo: string }

const input =
  "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100";

const num = (s: string) => (s.trim() === "" ? NaN : Number(s.replace(",", ".")));

interface Props {
  inicial?: Rubrica | RubricaIn;
  guardando: boolean;
  error: string | null;
  onGuardar: (data: RubricaIn) => void;
  onCancelar: () => void;
}

export default function RubricForm({ inicial, guardando, error, onGuardar, onCancelar }: Props) {
  const [nombre, setNombre] = useState(inicial?.nombre ?? "");
  const [descripcion, setDescripcion] = useState(inicial?.descripcion ?? "");
  const [escMin, setEscMin] = useState(String(inicial?.escala_min ?? 0));
  const [escMax, setEscMax] = useState(String(inicial?.escala_max ?? 5));
  const [filas, setFilas] = useState<Fila[]>(
    inicial?.criterios.map((c) => ({
      nombre: c.nombre_criterio, descripcion: c.descripcion ?? "", ponderacion: String(c.ponderacion), maximo: String(c.puntuacion_maxima),
    })) ?? [{ nombre: "", descripcion: "", ponderacion: "", maximo: "5" }],
  );
  const [errorLocal, setErrorLocal] = useState<string | null>(null);

  const suma = filas.reduce((s, f) => s + (num(f.ponderacion) || 0), 0);
  const sumaOk = Math.abs(suma - 100) <= 0.01;

  const cambiar = (i: number, campo: keyof Fila, v: string) =>
    setFilas(filas.map((f, j) => (j === i ? { ...f, [campo]: v } : f)));

  const repartir = () => {
    const n = filas.length;
    const base = Math.floor((100 / n) * 100) / 100;
    setFilas(filas.map((f, i) => ({ ...f, ponderacion: String(i === n - 1 ? +(100 - base * (n - 1)).toFixed(2) : base) })));
  };

  function enviar(e: FormEvent) {
    e.preventDefault();
    setErrorLocal(null);
    const min = num(escMin), max = num(escMax);
    if (!nombre.trim()) return setErrorLocal("Escribe un nombre para la rúbrica.");
    if (Number.isNaN(min) || Number.isNaN(max) || max <= min) return setErrorLocal("La escala máxima debe ser mayor que la mínima.");
    for (const [i, f] of filas.entries()) {
      if (!f.nombre.trim()) return setErrorLocal(`El criterio ${i + 1} necesita un nombre.`);
      const p = num(f.ponderacion), m = num(f.maximo);
      if (Number.isNaN(p) || p < 0 || p > 100) return setErrorLocal(`La ponderación del criterio ${i + 1} debe estar entre 0 y 100.`);
      if (Number.isNaN(m) || m <= 0) return setErrorLocal(`La puntuación máxima del criterio ${i + 1} debe ser mayor que 0.`);
    }
    if (!sumaOk) return setErrorLocal(`Las ponderaciones deben sumar 100 (ahora suman ${+suma.toFixed(2)}).`);
    onGuardar({
      nombre: nombre.trim(), descripcion: descripcion.trim() || null, escala_min: min, escala_max: max,
      criterios: filas.map((f) => ({ nombre_criterio: f.nombre.trim(), descripcion: f.descripcion.trim() || null, ponderacion: num(f.ponderacion), puntuacion_maxima: num(f.maximo) })),
    });
  }

  return (
    <form onSubmit={enviar} className="space-y-5" noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label htmlFor="r-nombre" className="mb-1 block text-sm font-medium">Nombre</label>
          <input id="r-nombre" className={input} value={nombre} onChange={(e) => setNombre(e.target.value)} />
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="r-desc" className="mb-1 block text-sm font-medium">Descripción (opcional)</label>
          <input id="r-desc" className={input} value={descripcion} onChange={(e) => setDescripcion(e.target.value)} />
        </div>
        <div>
          <label htmlFor="r-min" className="mb-1 block text-sm font-medium">Escala mínima</label>
          <input id="r-min" inputMode="decimal" className={input} value={escMin} onChange={(e) => setEscMin(e.target.value)} />
        </div>
        <div>
          <label htmlFor="r-max" className="mb-1 block text-sm font-medium">Escala máxima</label>
          <input id="r-max" inputMode="decimal" className={input} value={escMax} onChange={(e) => setEscMax(e.target.value)} />
        </div>
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold">Criterios</h3>
          <span className={`text-sm font-medium ${sumaOk ? "text-emerald-600" : "text-red-600"}`}>Suma: {+suma.toFixed(2)} / 100</span>
        </div>
        {filas.map((f, i) => (
          <div key={i} className="grid gap-2 rounded-lg border border-slate-200 p-3 sm:grid-cols-[1fr_6rem_6rem_auto]">
            <input aria-label={`Nombre del criterio ${i + 1}`} placeholder="Nombre del criterio" className={input} value={f.nombre} onChange={(e) => cambiar(i, "nombre", e.target.value)} />
            <input aria-label={`Ponderación del criterio ${i + 1}`} placeholder="Peso %" inputMode="decimal" className={input} value={f.ponderacion} onChange={(e) => cambiar(i, "ponderacion", e.target.value)} />
            <input aria-label={`Puntuación máxima del criterio ${i + 1}`} placeholder="Máx." inputMode="decimal" className={input} value={f.maximo} onChange={(e) => cambiar(i, "maximo", e.target.value)} />
            <button type="button" disabled={filas.length === 1} onClick={() => setFilas(filas.filter((_, j) => j !== i))} aria-label={`Quitar criterio ${i + 1}`}
              className="rounded-lg px-2 text-slate-400 hover:text-red-600 disabled:opacity-30"><Trash2 className="h-4 w-4" /></button>
            <input aria-label={`Descripción del criterio ${i + 1}`} placeholder="Descripción (opcional)" className={`${input} sm:col-span-4`} value={f.descripcion} onChange={(e) => cambiar(i, "descripcion", e.target.value)} />
          </div>
        ))}
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setFilas([...filas, { nombre: "", descripcion: "", ponderacion: "", maximo: escMax || "5" }])}
            className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50"><Plus className="h-4 w-4" /> Añadir criterio</button>
          <button type="button" onClick={repartir} className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50">Repartir pesos por igual</button>
        </div>
      </div>

      {(errorLocal || error) && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{errorLocal ?? error}</p>}

      <div className="flex gap-3">
        <button type="submit" disabled={guardando} className="rounded-lg bg-brand-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-600 disabled:opacity-60">
          {guardando ? "Guardando…" : inicial ? "Guardar cambios" : "Crear rúbrica"}
        </button>
        <button type="button" onClick={onCancelar} className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium hover:bg-slate-50">Cancelar</button>
      </div>
    </form>
  );
}
