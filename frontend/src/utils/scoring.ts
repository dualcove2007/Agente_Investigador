import type { CriterionResult } from "../types/evaluation";

/** Nota final = Σ (puntuación/máximo × ponderación) normalizada a la escala. */
export function calcularNota(criterios: CriterionResult[], escalaMax: number) {
  const totalPond = criterios.reduce((s, c) => s + c.ponderacion, 0) || 1;
  const fraccion =
    criterios.reduce((s, c) => s + (c.puntuacion / c.maximo) * c.ponderacion, 0) / totalPond;
  return { nota: fraccion * escalaMax, porcentaje: fraccion * 100 };
}

export const fmt = (n: number, d = 1) => n.toFixed(d);
