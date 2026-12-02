import type { FindingStatus, Priority } from "../../types/evaluation";

const pColors: Record<Priority, string> = {
  Crítica: "bg-red-100 text-red-700",
  Alta: "bg-orange-100 text-orange-700",
  Media: "bg-amber-100 text-amber-700",
  Baja: "bg-slate-100 text-slate-600",
};
const sColors: Record<FindingStatus, string> = {
  confirmado: "bg-red-100 text-red-700",
  posible: "bg-amber-100 text-amber-700",
  no_verificable: "bg-slate-100 text-slate-600",
};
const sLabels: Record<FindingStatus, string> = {
  confirmado: "Error confirmado",
  posible: "Posible incumplimiento",
  no_verificable: "No verificable",
};
const base = "rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap";

export const PriorityBadge = ({ p }: { p: Priority }) => <span className={`${base} ${pColors[p]}`}>{p}</span>;
export const StatusBadge2 = ({ s }: { s: FindingStatus }) => <span className={`${base} ${sColors[s]}`}>{sLabels[s]}</span>;
