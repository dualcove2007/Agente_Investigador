import { apiGet } from "./apiClient";
import type { HealthResponse } from "../types/health";

export const getHealth = () => apiGet<HealthResponse>("/health");
