import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function ReviewPredict() {
  const [meta, setMeta] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [form, setForm] = useState({
    price: 120, freight_value: 20, payment_installments: 1, weight_g: 1500,
    volume_cm3: 8000, photos_qty: 2, estimated_days: 15, category: "bed_bath_table",
    customer_state: "SP", customer_region: "Sudeste", seller_state: "SP",
    seller_region: "Sudeste", purchase_month: 6, purchase_dow: "Monday", same_state: 1,
    delivery_days: 12, delivery_delay_days: -3, is_late: 0,
  });
  const [out, setOut] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    api.metaOlap().then(setMeta).catch((e) => setErr(e.message));
    api.metaModels().then((m) => setMetrics(m.classification)).catch(() => {});
  }, []);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async () => {
    try {
      const body = { ...form };
      ["price", "freight_value", "weight_g", "volume_cm3", "estimated_days",
        "delivery_days", "delivery_delay_days"].forEach((k) => (body[k] = parseFloat(body[k])));
      ["payment_installments", "photos_qty", "purchase_month", "same_state", "is_late"]
        .forEach((k) => (body[k] = parseInt(body[k])));
      // is_late coherente con el retraso
      body.is_late = body.delivery_delay_days > 0 ? 1 : 0;
      setOut(await api.predictReview(body));
      setErr(null);
    } catch (e) { setErr(e.message); }
  };

  const best = metrics && metrics.models[metrics.best_model];

  return (
    <>
      <div className="card">
        <h3>⭐ ¿El pedido recibirá una reseña mala?</h3>
        <p className="muted">La reseña ocurre tras la entrega, así que el desempeño de entrega sí cuenta.</p>
        <div className="grid2">
          <div><label>Categoría</label>
            <select value={form.category} onChange={set("category")}>
              {meta?.options.categories.map((c) => <option key={c} value={c}>{c}</option>)}
            </select></div>
          <div><label>Estado del cliente</label>
            <select value={form.customer_state} onChange={set("customer_state")}>
              {meta?.options.customer_states.map((s) => <option key={s} value={s}>{s}</option>)}
            </select></div>
          <div><label>Días reales de entrega</label><input value={form.delivery_days} onChange={set("delivery_days")} /></div>
          <div><label>Retraso vs estimado (días, + = tarde)</label><input value={form.delivery_delay_days} onChange={set("delivery_delay_days")} /></div>
          <div><label>Precio (R$)</label><input value={form.price} onChange={set("price")} /></div>
          <div><label>Flete (R$)</label><input value={form.freight_value} onChange={set("freight_value")} /></div>
        </div>
        <br />
        <button className="primary" onClick={submit}>Predecir</button>
        {out && (
          <div className="result">
            <span className="badge" style={{
              background: out.prediction === "mala" ? "var(--bad)" : "var(--good)",
              color: "#06283d",
            }}>{out.prediction.toUpperCase()}</span>
            <span style={{ fontSize: 18, marginLeft: 12 }}>
              prob. reseña mala: {(out.prob_bad_review * 100).toFixed(1)}%</span>
          </div>
        )}
        {err && <p style={{ color: "var(--bad)" }}>Error: {err}</p>}
      </div>

      {best && (
        <div className="card">
          <h4>Modelo ganador: {metrics.best_model}</h4>
          <p className="muted">
            F1 {best.f1.toFixed(3)} · Recall {best.recall.toFixed(3)} ·
            Precisión {best.precision.toFixed(3)} · ROC-AUC {best.roc_auc.toFixed(3)}
            · reseñas malas: {(metrics.positive_rate * 100).toFixed(1)}%</p>
          <p className="muted">Comparados: {Object.keys(metrics.models).join(", ")}</p>
        </div>
      )}
    </>
  );
}
