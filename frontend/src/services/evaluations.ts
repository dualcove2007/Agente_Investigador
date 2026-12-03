import { apiDownload, apiGet, apiPost } from "./apiClient";
import type { EvaluacionCrear, EvaluacionDetalleApi, EvaluacionResumen } from "../types/api";
import type { ApaFinding, Evaluation, FindingStatus } from "../types/evaluation";
import { formatFecha } from "../utils/format";

export const listarEvaluaciones = () => apiGet<EvaluacionResumen[]>("/evaluations");
export const crearEvaluacion = (data: EvaluacionCrear) => apiPost<EvaluacionResumen>("/evaluations", data);
export const getEvaluacion = (id: number) => apiGet<EvaluacionDetalleApi>(`/evaluations/${id}`);

export const descargarInformePdf = (id: number, documento: string) => {
  const base = documento.replace(/\.[^.]+$/, "").replace(/[^\w\-]+/g, "_").slice(0, 60) || "evaluacion";
  return apiDownload(`/evaluations/${id}/report.pdf`, `informe_${base}.pdf`);
};

const ESTADOS: FindingStatus[] = ["confirmado", "posible", "no_verificable"];

/** Convierte la respuesta del backend al formato que usa la pantalla de resultados. */
export function adaptarEvaluacion(d: EvaluacionDetalleApi): Evaluation {
  const nota = (v: number | null | undefined) => v ?? 0;
  return {
    id: String(d.id),
    documento: d.documento_nombre,
    fecha: formatFecha(d.fecha_evaluacion),
    escala: { min: d.escala_min, max: d.escala_max },
    observaciones: d.observaciones_generales ?? "",
    subnotas: {
      apa: nota(d.subnotas.apa), metodologia: nota(d.subnotas.metodologia),
      redaccion: nota(d.subnotas.redaccion), tecnologico: nota(d.subnotas.tecnologico),
    },
    fortalezas: d.fortalezas,
    debilidades: d.debilidades,
    faltantes: d.faltantes,
    criterios: d.resultados.map((r) => ({
      id: String(r.id),
      nombre: r.nombre_criterio ?? "Criterio",
      descripcion: r.justificacion ?? "",
      ponderacion: r.ponderacion ?? 0,
      puntuacion: r.puntuacion,
      maximo: r.puntuacion_maxima ?? 5,
      fortalezas: r.fortalezas,
      debilidades: r.debilidades,
      evidencia: r.evidencia.length
        ? r.evidencia.map((e) => `pág. ${e.pagina}: «${e.cita}»`).join(" · ")
        : "No se encontró evidencia verificable en el texto.",
      falta: "",
      mejora: r.recomendaciones ?? "",
      confianza: r.nivel_confianza,
    })),
    apa: (d.apa?.hallazgos ?? []).map((h, i): ApaFinding => ({
      id: `apa${i}`,
      categoria: h.categoria,
      estado: (ESTADOS as string[]).includes(h.estado) ? (h.estado as FindingStatus) : "posible",
      descripcion: h.descripcion,
    })),
    recomendaciones: d.recomendaciones.map((r) => ({
      id: String(r.id),
      problema: r.problema,
      evidencia: r.evidencia ?? "",
      explicacion: r.explicacion ?? "",
      solucion: r.solucion ?? "",
      ejemplo: r.ejemplo_mejora ?? "",
      prioridad: r.prioridad,
      categoria: r.categoria,
    })),
  };
}
