// Cliente HTTP unico hacia la API FastAPI.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function get(path, params = {}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
  ).toString();
  const res = await fetch(`${BASE}${path}${qs ? "?" + qs : ""}`);
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  metaOlap: () => get("/meta/olap"),
  metaModels: () => get("/meta/models"),
  aggregate: (p) => get("/olap/aggregate", p),
  timeseries: (p) => get("/olap/timeseries", p),
  pivot: (p) => get("/olap/pivot", p),
  predictDelivery: (b) => post("/predict/delivery", b),
  predictReview: (b) => post("/predict/review", b),
};
