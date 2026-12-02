// Tipos que reflejan los schemas del backend (app/schemas/*.py)

export interface User {
  id: number;
  nombre: string;
  correo: string;
  fecha_registro: string;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  usuario: User;
}

export interface Documento {
  id: number;
  nombre_archivo: string;
  fecha_carga: string;
  estado_procesamiento: string;
  num_paginas: number;
  tamano_bytes: number;
  requiere_ocr: boolean;
  advertencias: string[];
}

export interface Seccion {
  title: string;
  level: number;
  page: number;
}

export interface DocumentoDetalle extends Documento {
  secciones: Seccion[];
  num_chunks: number;
}

export interface Chunk {
  indice: number;
  pagina_inicio: number;
  pagina_fin: number;
  seccion: string | null;
  texto: string;
}

export interface Criterio {
  id: number;
  nombre_criterio: string;
  descripcion: string | null;
  ponderacion: number;
  puntuacion_maxima: number;
}

export type CriterioIn = Omit<Criterio, "id">;

export interface RubricaImportada extends RubricaIn { advertencias: string[] }

export interface Rubrica {
  id: number;
  nombre: string;
  descripcion: string | null;
  escala_min: number;
  escala_max: number;
  origen: string;
  fecha_creacion: string;
  criterios: Criterio[];
}

export interface RubricaIn {
  nombre: string;
  descripcion: string | null;
  escala_min: number;
  escala_max: number;
  criterios: CriterioIn[];
}

export interface EvaluacionResumen {
  id: number;
  documento_id: number;
  documento_nombre: string;
  estado: string;
  calificacion_general: number | null;
  porcentaje_cumplimiento: number | null;
  escala_min: number;
  escala_max: number;
  es_estimacion: boolean;
  fecha_evaluacion: string;
  error: string | null;
}

export interface EvaluacionCrear {
  documento_id: number;
  rubrica_id: number | null;
  instrucciones: string | null;
}

export interface ResultadoCriterioApi {
  id: number;
  nombre_criterio: string | null;
  ponderacion: number | null;
  puntuacion_maxima: number | null;
  puntuacion: number;
  justificacion: string | null;
  fortalezas: string[];
  debilidades: string[];
  evidencia: { pagina: number; cita: string }[];
  recomendaciones: string | null;
  nivel_confianza: "alta" | "media" | "baja" | null;
}

export interface RecomendacionApi {
  id: number;
  categoria: string;
  problema: string;
  evidencia: string | null;
  explicacion: string | null;
  solucion: string | null;
  ejemplo_mejora: string | null;
  prioridad: "Crítica" | "Alta" | "Media" | "Baja";
  estado_hallazgo: string;
}

export interface EvaluacionDetalleApi extends EvaluacionResumen {
  observaciones_generales: string | null;
  fortalezas: string[];
  debilidades: string[];
  faltantes: string[];
  subnotas: { apa?: number | null; metodologia?: number | null; redaccion?: number | null; tecnologico?: number | null };
  apa: { puntuacion: number | null; hallazgos: { categoria: string; estado: string; descripcion: string }[]; observaciones: string | null } | null;
  resultados: ResultadoCriterioApi[];
  recomendaciones: RecomendacionApi[];
}

export interface ChatRespuesta {
  conversacion_id: number;
  respuesta: { id: number; rol: "assistant"; contenido: string; fecha: string };
}
