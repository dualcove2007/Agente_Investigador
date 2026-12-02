import { apiDelete, apiGet, apiUpload } from "./apiClient";
import type { Chunk, Documento, DocumentoDetalle } from "../types/api";

export const listarDocumentos = () => apiGet<Documento[]>("/documents");
export const getDocumento = (id: number) => apiGet<DocumentoDetalle>(`/documents/${id}`);
export const getChunks = (id: number) => apiGet<Chunk[]>(`/documents/${id}/chunks`);
export const eliminarDocumento = (id: number) => apiDelete(`/documents/${id}`);
export const subirDocumento = (file: File, onProgress?: (pct: number) => void) =>
  apiUpload<Documento>("/documents", file, onProgress);
