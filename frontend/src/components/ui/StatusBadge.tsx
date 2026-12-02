import { CheckCircle2, XCircle } from "lucide-react";

export default function StatusBadge({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3">
      {ok ? (
        <CheckCircle2 className="h-5 w-5 text-emerald-500" />
      ) : (
        <XCircle className="h-5 w-5 text-red-500" />
      )}
      <span className="text-sm font-medium">{label}</span>
      <span className={`ml-auto text-xs ${ok ? "text-emerald-600" : "text-red-600"}`}>
        {ok ? "Conectado" : "Sin conexión"}
      </span>
    </div>
  );
}
