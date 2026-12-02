import type { CriterionResult, Evaluation } from "../types/evaluation";

const crit = (
  id: string, nombre: string, ponderacion: number, puntuacion: number,
  extra: Partial<CriterionResult>,
): CriterionResult => ({
  id, nombre, ponderacion, puntuacion, maximo: 5,
  descripcion: "", fortalezas: [], debilidades: [], evidencia: "", falta: "",confianza: null, mejora: "",
  ...extra,
});

const criterios: CriterionResult[] = [
  crit("c1", "Planteamiento del problema", 20, 4, {
    descripcion: "Describe el problema, su contexto y la pregunta de investigación.",
    fortalezas: ["Contextualiza la situación de los pequeños distribuidores."],
    debilidades: ["La pregunta de investigación no cuantifica la magnitud del problema."],
    evidencia: "Sección 1.1, pág. 4 (ejemplo).",
    falta: "Datos o antecedentes que dimensionen el problema.",
    mejora: "Añadir una cifra o fuente que respalde la gravedad del problema.",
  }),
  crit("c2", "Objetivos", 15, 3.5, {
    descripcion: "Objetivo general y específicos coherentes y medibles.",
    fortalezas: ["El objetivo general usa un verbo en infinitivo."],
    debilidades: ["Los objetivos específicos no siguen una secuencia lógica."],
    evidencia: "Sección 1.3, pág. 6 (ejemplo).",
    falta: "Un objetivo específico de validación.",
    mejora: "Ordenar: diagnóstico, diseño, desarrollo y evaluación.",
  }),
  crit("c3", "Justificación", 10, 3, {
    descripcion: "Explica la relevancia y el beneficio del proyecto.",
    debilidades: ["Es general y no menciona beneficiarios concretos."],
    evidencia: "Sección 1.4, pág. 7 (ejemplo).",
    falta: "Impacto esperado para tiendas rurales.",
    mejora: "Vincular la justificación con los beneficiarios y su contexto.",
  }),
  crit("c4", "Marco teórico", 15, 3, {
    descripcion: "Fundamentación conceptual pertinente y actualizada.",
    fortalezas: ["Aborda conceptos de aplicaciones móviles offline-first."],
    debilidades: ["Hay pocas fuentes de los últimos cinco años."],
    evidencia: "Capítulo 2, págs. 9–15 (ejemplo).",
    falta: "Teoría sobre logística de última milla.",
    mejora: "Incorporar fuentes recientes y arbitradas.",
  }),
  crit("c5", "Metodología", 25, 3.5, {
    descripcion: "Enfoque, diseño, técnicas e instrumentos coherentes con los objetivos.",
    fortalezas: ["Define fases claras de desarrollo."],
    debilidades: ["No describe población ni muestra para las entrevistas."],
    evidencia: "Capítulo 3, págs. 16–22 (ejemplo).",
    falta: "Criterios de selección de participantes.",
    mejora: "Definir población, muestreo e instrumentos con su validación.",
  }),
  crit("c6", "Referencias y formato APA", 15, 4, {
    descripcion: "Citas y referencias según APA 7.",
    fortalezas: ["Las citas siguen el formato autor-año."],
    debilidades: ["Algunas referencias carecen de DOI o URL."],
    evidencia: "Lista de referencias, págs. 30–32 (ejemplo).",
    falta: "Verificar correspondencia entre citas y referencias.",
    mejora: "Completar DOI/URL y ordenar alfabéticamente.",
  }),
];

export const evaluaciones: Evaluation[] = [
  {
    id: "demo-1",
    documento: "Aplicación móvil para pedidos, rutas y entregas en tiendas rurales.pdf",
    fecha: "2026-11-28",
    escala: { min: 0, max: 5 },
    observaciones:
      "Propuesta con una idea clara y pertinente. El trabajo de campo está pendiente, por lo que no se evalúan resultados ni conclusiones como ejecutados.",
    subnotas: { apa: 78, metodologia: 68, redaccion: 74, tecnologico: 72 },
    fortalezas: [
      "Problema real y contextualizado en zona rural.",
      "Funcionalidades de la aplicación bien identificadas.",
      "Considera escenarios de conectividad limitada.",
    ],
    debilidades: [
      "Objetivos específicos sin secuencia lógica.",
      "Metodología sin población ni muestra definidas.",
      "Marco teórico con fuentes poco actualizadas.",
    ],
    faltantes: [
      "Requerimientos no funcionales.",
      "Plan de pruebas y validación.",
      "Instrumentos de recolección de datos.",
    ],
    criterios,
    apa: [
      { id: "a1", categoria: "Citas", estado: "confirmado", descripcion: "Dos citas del texto no aparecen en la lista de referencias." },
      { id: "a2", categoria: "Referencias", estado: "posible", descripcion: "Varias referencias parecen carecer de DOI o URL." },
      { id: "a3", categoria: "Formato general", estado: "no_verificable", descripcion: "No se pudo comprobar el interlineado ni los márgenes desde el PDF." },
      { id: "a4", categoria: "Tablas y figuras", estado: "posible", descripcion: "La Figura 3 no tiene fuente indicada." },
    ],
    recomendaciones: [
      {
        id: "r1", prioridad: "Crítica", categoria: "Metodología",
        problema: "No se define población ni muestra para las entrevistas.",
        evidencia: "Capítulo 3, pág. 18 (ejemplo).",
        explicacion: "Sin población y muestra no es posible justificar la validez de los datos de campo.",
        solucion: "Describir quiénes participarán, cuántos y con qué criterios se seleccionan.",
        ejemplo: "«Se entrevistará a N distribuidores y M tiendas del corregimiento, seleccionados por conveniencia según su disponibilidad.»",
      },
      {
        id: "r2", prioridad: "Alta", categoria: "Objetivos",
        problema: "Los objetivos específicos no siguen una secuencia lógica.",
        evidencia: "Sección 1.3, pág. 6 (ejemplo).",
        explicacion: "Deben ser pasos progresivos que conduzcan al objetivo general.",
        solucion: "Ordenar en diagnóstico, diseño, desarrollo y evaluación.",
        ejemplo: "1) Identificar requerimientos. 2) Diseñar la arquitectura. 3) Desarrollar el prototipo. 4) Validar con usuarios.",
      },
      {
        id: "r3", prioridad: "Media", categoria: "Marco teórico",
        problema: "Pocas fuentes recientes y arbitradas.",
        evidencia: "Capítulo 2 (ejemplo).",
        explicacion: "Un marco teórico actualizado refuerza la pertinencia científica.",
        solucion: "Agregar fuentes de los últimos cinco años en bases académicas.",
        ejemplo: "Incluir artículos sobre aplicaciones offline-first en logística.",
      },
      {
        id: "r4", prioridad: "Baja", categoria: "APA",
        problema: "Figura 3 sin fuente.",
        evidencia: "Pág. 14 (ejemplo).",
        explicacion: "APA 7 exige indicar la fuente o aclarar que es elaboración propia.",
        solucion: "Añadir nota bajo la figura.",
        ejemplo: "Nota. Elaboración propia.",
      },
    ],
  },
  {
    id: "demo-2",
    documento: "Ejemplo anterior de anteproyecto.pdf",
    fecha: "2026-11-20",
    escala: { min: 0, max: 5 },
    observaciones: "Evaluación de ejemplo para el historial.",
    subnotas: { apa: 60, metodologia: 55, redaccion: 65, tecnologico: 58 },
    fortalezas: ["Tema relevante."],
    debilidades: ["Metodología débil."],
    faltantes: ["Justificación."],
    criterios: criterios.map((c) => ({ ...c, puntuacion: Math.max(0, c.puntuacion - 1) })),
    apa: [],
    recomendaciones: [],
  },
];

export const getEvaluation = (id: string) => evaluaciones.find((e) => e.id === id);
