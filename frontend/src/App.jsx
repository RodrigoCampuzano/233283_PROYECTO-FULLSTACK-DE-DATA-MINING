import { useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import DeliveryPredict from "./pages/DeliveryPredict.jsx";
import ReviewPredict from "./pages/ReviewPredict.jsx";

const TABS = {
  olap: { label: "📊 Dashboard OLAP", comp: Dashboard },
  delivery: { label: "🚚 Predecir entrega", comp: DeliveryPredict },
  review: { label: "⭐ Predecir reseña", comp: ReviewPredict },
};

export default function App() {
  const [tab, setTab] = useState("olap");
  const Active = TABS[tab].comp;
  return (
    <>
      <header>
        <h1>Olist · Pipeline de Minería de Datos</h1>
        <p>Warehouse DuckDB + modelos ML servidos por FastAPI · Corte 1</p>
      </header>
      <nav>
        {Object.entries(TABS).map(([k, v]) => (
          <button key={k} className={tab === k ? "active" : ""} onClick={() => setTab(k)}>
            {v.label}
          </button>
        ))}
      </nav>
      <main>
        <Active />
      </main>
    </>
  );
}
