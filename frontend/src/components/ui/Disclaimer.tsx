import { Info } from "lucide-react";

export default function Disclaimer({ demo = true }: { demo?: boolean }) {
  return (
    <div className="flex gap-2 rounded-lg border border-brand-100 bg-brand-50 px-4 py-3 text-sm text-brand-700">
      <Info className="mt-0.5 h-4 w-4 shrink-0" />
      <p>
        Esta calificación es una <strong>estimación académica fundamentada</strong>, no una nota oficial del docente.
        {demo && " Los datos mostrados son de ejemplo hasta conectar el agente de IA (Fase 5)."}
      </p>
    </div>
  );
}
