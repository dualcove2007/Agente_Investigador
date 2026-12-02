import { apiPost } from "./apiClient";
import type { ChatRespuesta } from "../types/api";

export const enviarMensaje = (data: { mensaje: string; evaluacion_id?: number; conversacion_id?: number }) =>
  apiPost<ChatRespuesta>("/chat", data);
