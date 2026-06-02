import { useEffect, useState } from "react";
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid,
} from "recharts";
import { api } from "../api.js";

const MEASURES = [
  ["revenue", "Ingresos"], ["orders", "Pedidos"], ["items", "Items"],
  ["avg_delivery_days", "Días entrega (prom)"], ["late_rate", "Tasa de retraso"],
  ["avg_review", "Reseña (prom)"],
];
const DIMENSIONS = [
  ["category", "Categoría"], ["customer_state", "Estado cliente"],
  ["customer_region", "Región cliente"], ["seller_state", "Estado vendedor"],
];

export default function Dashboard() {
  const [meta, setMeta] = useState(null);
  const [dimension, setDimension] = useState("category");
  const [measure, setMeasure] = useState("revenue");
  const [region, setRegion] = useState("all");
  const [bars, setBars] = useState([]);
  const [series, setSeries] = useState([]);
  const [pivot, setPivot] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => { api.metaOlap().then(setMeta).catch((e) => setErr(e.message)); }, []);

  useEffect(() => {
    api.aggregate({ dimension, measure, customer_region: region, limit: 12 })
      .then((r) => setBars(r.data)).catch((e) => setErr(e.message));
    api.timeseries({ measure }).then((r) => setSeries(r.data)).catch(() => {});
    api.pivot({ rows: "customer_region", cols: "category", measure })
      .then(setPivot).catch(() => {});
  }, [dimension, measure, region]);

  if (err) return <div className="card" style={{ color: "var(--bad)" }}>
    Error: {err}. ¿Está corriendo la API en :8000 y existe el warehouse?</div>;

  return (
    <>
      <div className="card">
        <div className="row">
          <div><label>Medida</label>
            <select value={measure} onChange={(e) => setMeasure(e.target.value)}>
              {MEASURES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </select></div>
          <div><label>Dimensión (drill)</label>
            <select value={dimension} onChange={(e) => setDimension(e.target.value)}>
              {DIMENSIONS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </select></div>
          <div><label>Región (slice)</label>
            <select value={region} onChange={(e) => setRegion(e.target.value)}>
              <option value="all">Todas</option>
              {meta?.options.regions.map((r) => <option key={r} value={r}>{r}</option>)}
            </select></div>
        </div>
      </div>

      <div className="card">
        <h3>{MEASURES.find((m) => m[0] === measure)[1]} por {DIMENSIONS.find((d) => d[0] === dimension)[1]}</h3>
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={bars} margin={{ left: 10, bottom: 60 }}>
            <CartesianGrid stroke="#334155" />
            <XAxis dataKey="label" angle={-35} textAnchor="end" interval={0}
              height={70} tick={{ fill: "#94a3b8", fontSize: 11 }} />
            <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
            <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
            <Bar dataKey="value" fill="#38bdf8" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h3>Serie temporal (por mes)</h3>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={series} margin={{ left: 10, bottom: 30 }}>
            <CartesianGrid stroke="#334155" />
            <XAxis dataKey="period" tick={{ fill: "#94a3b8", fontSize: 10 }} />
            <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
            <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
            <Line dataKey="value" stroke="#34d399" dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {pivot && (
        <div className="card">
          <h3>Pivot: Región × Categoría (top 8)</h3>
          <div style={{ overflowX: "auto" }}>
            <table>
              <thead><tr><th>Región</th>
                {pivot.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
              <tbody>
                {pivot.index.map((r, i) => (
                  <tr key={r}><td>{r}</td>
                    {pivot.matrix[i].map((v, j) => <td key={j}>{v.toLocaleString()}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
