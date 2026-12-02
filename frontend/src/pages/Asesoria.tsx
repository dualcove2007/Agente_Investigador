import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Loader2, Send } from "lucide-react";
import Card from "../components/ui/Card";
import { getEvaluacion, listarEvaluaciones } from "../services/evaluations";
import { enviarMensaje } from "../services/chat";
import { ApiError } from "../services/apiClient";
import type { ChatMessage } from "../types/evaluation";
import type { ChatRespuesta } from "../types/api";

const SUGERIDAS = [
  "¿Cómo puedo mejorar mi planteamiento del problema?",
  "¿Mis objetivos están correctamente formulados?",
  "¿Qué errores APA debo corregir primero?",
  "¿Qué criterios de la rúbrica estoy incumpliendo?",
];

export default function Asesoria() {
  const { id } = useParams();
  return id ? <Chat evaluacionId={Number(id)} /> : <Selector />;
}

function Selector() {
  const evals = useQuery({ queryKey: ["evaluaciones"], queryFn: listarEvaluaciones });
  const listas = (evals.data ?? []).filter((e) => e.estado === "completada");
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-bold tracking-tight">Asesoría académica</h1>
      <Card>
        {evals.isLoading ? <p className="text-sm text-slate-500">Cargando…</p> : listas.length === 0 ? (
          <p className="text-sm text-slate-500">Primero necesitas una evaluación completada. <Link to="/nueva-evaluacion" className="font-medium text-brand-600 hover:underline">Crear una</Link>.</p>
        ) : (
          <>
            <p className="mb-2 text-sm text-slate-600">Elige el trabajo sobre el que quieres consultar:</p>
            <ul className="divide-y divide-slate-100 text-sm">
              {listas.map((e) => <li key={e.id} className="py-2"><Link to={`/asesoria/${e.id}`} className="text-brand-600 hover:underline">{e.documento_nombre}</Link></li>)}
            </ul>
          </>
        )}
      </Card>
    </div>
  );
}

function Chat({ evaluacionId }: { evaluacionId: number }) {
  const ev = useQuery({ queryKey: ["evaluacion", String(evaluacionId)], queryFn: () => getEvaluacion(evaluacionId) });
  const [mensajes, setMensajes] = useState<ChatMessage[]>([]);
  const [conversacionId, setConversacionId] = useState<number | undefined>();
  const [texto, setTexto] = useState("");
  const fin = useRef<HTMLDivElement>(null);

  const envio = useMutation<ChatRespuesta, ApiError, string>({
    mutationFn: (mensaje) => enviarMensaje(conversacionId ? { mensaje, conversacion_id: conversacionId } : { mensaje, evaluacion_id: evaluacionId }),
    onSuccess: (r) => {
      setConversacionId(r.conversacion_id);
      setMensajes((m) => [...m, { id: `a${r.respuesta.id}`, rol: "assistant", contenido: r.respuesta.contenido }]);
    },
  });

  useEffect(() => { fin.current?.scrollIntoView({ behavior: "smooth" }); }, [mensajes, envio.isPending]);

  const enviar = (t: string) => {
    const limpio = t.trim();
    if (!limpio || envio.isPending) return;
    setMensajes((m) => [...m, { id: `u${Date.now()}`, rol: "user", contenido: limpio }]);
    setTexto("");
    envio.mutate(limpio);
  };

  if (ev.isError) return <p role="alert">{ev.error.message} <Link to="/historial" className="text-brand-600 underline">Volver al historial</Link></p>;

  return (
    <div className="mx-auto flex h-[calc(100vh-5rem)] max-w-3xl flex-col">
      <h1 className="mb-4 text-2xl font-bold tracking-tight">Asesoría académica</h1>
      <div className="flex-1 space-y-3 overflow-y-auto rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex justify-start">
          <p className="max-w-[80%] rounded-2xl bg-slate-100 px-4 py-2 text-sm text-slate-800">
            Hola, soy tu asesor académico. Tengo el contexto de «{ev.data?.documento_nombre ?? "tu documento"}» y de su evaluación. ¿Qué te gustaría revisar?
          </p>
        </div>
        {mensajes.map((m) => (
          <div key={m.id} className={`flex ${m.rol === "user" ? "justify-end" : "justify-start"}`}>
            <p className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-4 py-2 text-sm ${m.rol === "user" ? "bg-brand-500 text-white" : "bg-slate-100 text-slate-800"}`}>{m.contenido}</p>
          </div>
        ))}
        {envio.isPending && <p className="flex items-center gap-2 text-sm text-slate-500" aria-live="polite"><Loader2 className="h-4 w-4 animate-spin" />Pensando…</p>}
        {envio.isError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{envio.error.message}</p>}
        <div ref={fin} />
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {SUGERIDAS.map((s) => (
          <button key={s} onClick={() => enviar(s)} disabled={envio.isPending} className="rounded-full border border-slate-300 bg-white px-3 py-1 text-xs text-slate-600 hover:bg-slate-50 disabled:opacity-50">{s}</button>
        ))}
      </div>
      <div className="mt-3 flex gap-2">
        <input value={texto} maxLength={2000} onChange={(e) => setTexto(e.target.value)} onKeyDown={(e) => e.key === "Enter" && enviar(texto)}
          placeholder="Escribe tu pregunta…" className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100" />
        <button onClick={() => enviar(texto)} disabled={envio.isPending} aria-label="Enviar" className="rounded-lg bg-brand-500 px-4 text-white hover:bg-brand-600 disabled:opacity-50"><Send className="h-4 w-4" /></button>
      </div>
    </div>
  );
}
