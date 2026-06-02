import { useEffect, useState } from "react";
import { api } from "../api.js";

const REGION_OF = {}; // se llena desde meta si hiciera falta

export default function DeliveryPredict() {
  const [meta, setMeta] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [form, setForm] = useState({
    price: 120, freight_value: 20, payment_installments: 1, weight_g: 1500,
    volume_cm3: 8000, photos_qty: 2, estimated_days: 15, category: "bed_bath_table",
    customer_state: "SP", customer_region: "Sudeste", seller_state: "SP",
    seller_region: "Sudeste", purchase_month: 6, purchase_dow: "Monday", same_state: 1,
  });
  const [out, setOut] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    api.metaOlap().then(setMeta).catch((e) => setErr(e.message));
    api.metaModels().then((m) => setMetrics(m.regression)).catch(() => {});
  }, []);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async () => {
    try {
      const body = { ...form };
      ["price", "freight_value", "weight_g", "volume_cm3", "estimated_days"]
        .forEach((k) => (body[k] = parseFloat(body[k])));
      ["payment_installments", "photos_qty", "purchase_month", "same_state"]
        .forEach((k) => (body[k] = parseInt(body[k])));
      setOut(await api.predictDelivery(body));
      setErr(null);
    } catch (e) { setErr(e.message); }
  };

  return (
    <>
      <div className="card">
        <h3>🚚 Estimar días de entrega de un pedido</h3>
        <p className="muted">El modelo solo usa información conocida al momento de la compra.</p>
        <div className="grid2">
          <div><label>Categoría</label>
            <select value={form.category} onChange={set("category")}>
              {meta?.options.categories.map((c) => <option key={c} value={c}>{c}</option>)}
            </select></div>
          <div><label>Estado del cliente</label>
            <select value={form.customer_state} onChange={set("customer_state")}>
              {meta?.options.customer_states.map((s) => <option key={s} value={s}>{s}</option>)}
            </select></div>
          <div><label>Precio (R$)</label><input value={form.price} onChange={set("price")} /></div>
          <div><label>Flete (R$)</label><input value={form.freight_value} onChange={set("freight_value")} /></div>
          <div><label>Peso (g)</label><input value={form.weight_g} onChange={set("weight_g")} /></div>
          <div><label>Volumen (cm³)</label><input value={form.volume_cm3} onChange={set("volume_cm3")} /></div>
          <div><label>Días estimados (Olist)</label><input value={form.estimated_days} onChange={set("estimated_days")} /></div>
          <div><label>Mes de compra (1-12)</label><input value={form.purchase_month} onChange={set("purchase_month")} /></div>
        </div>
        <br />
        <button className="primary" onClick={submit}>Predecir</button>
        {out && <div className="result">≈ {out.predicted_delivery_days} días</div>}
        {err && <p style={{ color: "var(--bad)" }}>Error: {err}</p>}
      </div>

      {metrics && (
        <div className="card">
          <h4>Modelo: {metrics.best_model}</h4>
          <p className="muted">Test → RMSE {metrics.test.rmse.toFixed(2)} días ·
            MAE {metrics.test.mae.toFixed(2)} · R² {metrics.test.r2.toFixed(3)}
            · {metrics.n_rows.toLocaleString()} pedidos</p>
        </div>
      )}
    </>
  );
}
