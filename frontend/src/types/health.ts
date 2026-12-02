export interface HealthResponse {
  status: "ok" | "degraded";
  app: string;
  database: boolean;
  redis: boolean;
}
