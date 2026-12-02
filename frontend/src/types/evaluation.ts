export type Priority = "Crítica" | "Alta" | "Media" | "Baja";
export type FindingStatus = "confirmado" | "posible" | "no_verificable";

export interface CriterionResult {
  id: string;
  nombre: string;
  descripcion: string;
  ponderacion: number; // porcentaje, la suma de todos = 100
  puntuacion: number;
  maximo: number;
  fortalezas: string[];
  debilidades: string[];
  evidencia: string;
  falta: string;
  confianza: "alta" | "media" | "baja" | null;
  mejora: string;
}

export interface ApaFinding {
  id: string;
  categoria: string;
  estado: FindingStatus;
  descripcion: string;
}

export interface Recommendation {
  id: string;
  problema: string;
  evidencia: string;
  explicacion: string;
  solucion: string;
  ejemplo: string;
  prioridad: Priority;
  categoria: string;
}

export interface Evaluation {
  id: string;
  documento: string;
  fecha: string;
  escala: { min: number; max: number };
  observaciones: string;
  subnotas: { apa: number; metodologia: number; redaccion: number; tecnologico: number }; // 0-100
  fortalezas: string[];
  debilidades: string[];
  faltantes: string[];
  criterios: CriterionResult[];
  apa: ApaFinding[];
  recomendaciones: Recommendation[];
}

export interface ChatMessage {
  id: string;
  rol: "user" | "assistant";
  contenido: string;
}
