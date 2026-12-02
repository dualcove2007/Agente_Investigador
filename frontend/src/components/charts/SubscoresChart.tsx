import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Evaluation } from "../../types/evaluation";

export default function SubscoresChart({ s }: { s: Evaluation["subnotas"] }) {
  const data = [
    { nombre: "APA", valor: s.apa },
    { nombre: "Metodología", valor: s.metodologia },
    { nombre: "Redacción", valor: s.redaccion },
    { nombre: "Tecnológico", valor: s.tecnologico },
  ];
  return (
    <div className="h-60 w-full">
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#94a3b8" strokeOpacity={0.3} />
          <XAxis dataKey="nombre" fontSize={12} tick={{ fill: "#94a3b8" }} />
          <YAxis domain={[0, 100]} fontSize={12} tick={{ fill: "#94a3b8" }} />
          <Tooltip formatter={(v) => `${v}%`} cursor={{ fill: "rgba(148,163,184,0.15)" }} />
          <Bar dataKey="valor" fill="#0d9488" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
