import { apiDelete, apiGet, apiPost, apiPut, apiUpload } from "./apiClient";
import type { Rubrica, RubricaIn, RubricaImportada } from "../types/api";

export const listarRubricas = () => apiGet<Rubrica[]>("/rubrics");
export const crearRubrica = (data: RubricaIn) => apiPost<Rubrica>("/rubrics", data);
export const actualizarRubrica = (id: number, data: RubricaIn) => apiPut<Rubrica>(`/rubrics/${id}`, data);
export const eliminarRubrica = (id: number) => apiDelete(`/rubrics/${id}`);

export const importarRubricaPdf = (file: File) => apiUpload<RubricaImportada>("/rubrics/import-pdf", file);
