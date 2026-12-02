import { useRef, useState } from "react";
import { CheckCircle2, FileText, UploadCloud, X } from "lucide-react";

const MAX_MB = 25;

async function validar(file: File): Promise<string | null> {
  if (!file.name.toLowerCase().endsWith(".pdf")) return "El archivo debe tener formato PDF.";
  if (file.size === 0) return "El archivo está vacío.";
  if (file.size > MAX_MB * 1024 * 1024) return `El archivo supera el máximo de ${MAX_MB} MB.`;
  const head = await file.slice(0, 5).text();
  if (head !== "%PDF-") return "El archivo no parece un PDF válido (posiblemente está corrupto).";
  return null;
}

const tamano = (b: number) => (b > 1048576 ? `${(b / 1048576).toFixed(2)} MB` : `${(b / 1024).toFixed(1)} KB`);

interface Props {
  titulo: string;
  ayuda: string;
  file: File | null;
  onChange: (f: File | null) => void;
}

export default function FileDropzone({ titulo, ayuda, file, onChange }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handle = async (f: File | undefined) => {
    if (!f) return;
    const err = await validar(f);
    setError(err);
    onChange(err ? null : f);
  };

  return (
    <div>
      <p className="mb-2 text-sm font-medium">{titulo}</p>
      {file ? (
        <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3">
          <FileText className="h-6 w-6 text-emerald-600" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{file.name}</p>
            <p className="text-xs text-slate-500">{tamano(file.size)}</p>
          </div>
          <CheckCircle2 className="h-5 w-5 text-emerald-500" />
          <button onClick={() => onChange(null)} aria-label="Quitar archivo"><X className="h-4 w-4 text-slate-400 hover:text-slate-700" /></button>
        </div>
      ) : (
        <div
          onClick={() => input.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); handle(e.dataTransfer.files[0]); }}
          className={`flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${over ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-white hover:border-slate-400"}`}
        >
          <UploadCloud className="h-8 w-8 text-slate-400" />
          <p className="text-sm text-slate-600">Arrastra tu PDF aquí o <span className="font-semibold text-brand-600">selecciónalo</span></p>
          <p className="text-xs text-slate-400">{ayuda}</p>
          <input ref={input} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => { handle(e.target.files?.[0]); e.target.value = ""; }} />
        </div>
      )}
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
    </div>
  );
}
