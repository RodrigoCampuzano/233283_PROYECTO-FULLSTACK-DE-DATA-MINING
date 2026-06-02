"""
API del proyecto: sirve consultas OLAP sobre el warehouse + inferencia en vivo
de los dos modelos. El frontend consume estos endpoints (nada precocinado).

Arranque:  uvicorn api.main:app --reload   (desde la raiz del repo)
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import db

ART = Path(__file__).resolve().parent.parent / "pipeline" / "artifacts"

app = FastAPI(title="Olist Data Mining API", version="1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

# ---- Carga perezosa de modelos / metricas ----
_cache = {}


def _load(name, filename):
    if name not in _cache:
        path = ART / filename
        if not path.exists():
            raise HTTPException(503, f"Falta {filename}. Ejecuta `make train`.")
        _cache[name] = joblib.load(path) if filename.endswith(".joblib") \
            else json.load(open(path))
    return _cache[name]


# =====================  OLAP  =====================
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/meta/olap")
def meta_olap():
    """Dimensiones, medidas y valores de filtro disponibles para el dashboard."""
    con = db.connect()
    opts = {
        "categories": [r[0] for r in con.execute(
            "SELECT DISTINCT category FROM dim_product WHERE category IS NOT NULL ORDER BY 1").fetchall()],
        "customer_states": [r[0] for r in con.execute(
            "SELECT DISTINCT state FROM dim_customer WHERE state IS NOT NULL ORDER BY 1").fetchall()],
        "regions": [r[0] for r in con.execute(
            "SELECT DISTINCT region FROM dim_customer WHERE region IS NOT NULL ORDER BY 1").fetchall()],
        "years": [r[0] for r in con.execute(
            "SELECT DISTINCT year FROM dim_date ORDER BY 1").fetchall()],
    }
    con.close()
    return {"dimensions": list(db.DIMENSIONS), "measures": list(db.MEASURES), "options": opts}


@app.get("/olap/aggregate")
def olap_aggregate(dimension: str, measure: str = "revenue",
                   category: str = "all", customer_region: str = "all",
                   year: int | None = None, limit: int = 20):
    """Group-by generico (roll-up / drill-down / slice & dice)."""
    if dimension not in db.DIMENSIONS:
        raise HTTPException(400, f"dimension invalida. Usa: {list(db.DIMENSIONS)}")
    if measure not in db.MEASURES:
        raise HTTPException(400, f"measure invalida. Usa: {list(db.MEASURES)}")

    col, agg = db.DIMENSIONS[dimension], db.MEASURES[measure]
    where, params = db.build_where(
        {"category": category, "customer_region": customer_region, "year": year})
    sql = (f"SELECT {col} AS label, {agg} AS value {db.BASE_FROM}{where} "
           f"GROUP BY {col} ORDER BY value DESC NULLS LAST LIMIT {int(limit)}")
    con = db.connect()
    rows = con.execute(sql, params).fetchall()
    con.close()
    return {"dimension": dimension, "measure": measure,
            "data": [{"label": str(l), "value": round(v, 2) if v is not None else None}
                     for l, v in rows]}


@app.get("/olap/timeseries")
def olap_timeseries(measure: str = "revenue", category: str = "all"):
    if measure not in db.MEASURES:
        raise HTTPException(400, "measure invalida")
    agg = db.MEASURES[measure]
    where, params = db.build_where({"category": category})
    sql = (f"SELECT d.year AS y, d.month AS m, {agg} AS value {db.BASE_FROM}{where} "
           f"GROUP BY d.year, d.month ORDER BY d.year, d.month")
    con = db.connect()
    rows = con.execute(sql, params).fetchall()
    con.close()
    return {"measure": measure,
            "data": [{"period": f"{y}-{m:02d}", "value": round(v, 2) if v else None}
                     for y, m, v in rows]}


@app.get("/olap/pivot")
def olap_pivot(rows: str = "customer_region", cols: str = "category",
               measure: str = "revenue"):
    """Pivot: rows x cols con una medida (rota dimensiones del cubo)."""
    if rows not in db.DIMENSIONS or cols not in db.DIMENSIONS:
        raise HTTPException(400, "dimension invalida")
    if measure not in db.MEASURES:
        raise HTTPException(400, "measure invalida")
    rc, cc, agg = db.DIMENSIONS[rows], db.DIMENSIONS[cols], db.MEASURES[measure]
    sql = (f"SELECT {rc} AS rlab, {cc} AS clab, {agg} AS value {db.BASE_FROM} "
           f"GROUP BY {rc}, {cc}")
    con = db.connect()
    raw = con.execute(sql).fetchall()
    con.close()
    df = pd.DataFrame(raw, columns=["rlab", "clab", "value"])
    # top 8 columnas por total para que el pivot sea legible
    top_cols = (df.groupby("clab")["value"].sum().sort_values(ascending=False)
                .head(8).index.tolist())
    df = df[df["clab"].isin(top_cols)]
    table = df.pivot_table(index="rlab", columns="clab", values="value",
                           aggfunc="sum").fillna(0).round(2)
    return {"rows": rows, "cols": cols, "measure": measure,
            "columns": [str(c) for c in table.columns],
            "index": [str(i) for i in table.index],
            "matrix": table.values.tolist()}


# =====================  INFERENCIA  =====================
@app.get("/meta/models")
def meta_models():
    return {"regression": _load("m_reg", "metrics_regression.json"),
            "classification": _load("m_clf", "metrics_classification.json")}


class DeliveryInput(BaseModel):
    price: float = 100.0
    freight_value: float = 20.0
    payment_installments: int = 1
    weight_g: float = 1000.0
    volume_cm3: float = 5000.0
    photos_qty: int = 1
    estimated_days: float = 15.0
    category: str = "bed_bath_table"
    customer_state: str = "SP"
    customer_region: str = "Sudeste"
    seller_state: str = "SP"
    seller_region: str = "Sudeste"
    purchase_month: int = 6
    purchase_dow: str = "Monday"
    same_state: int = 1


@app.post("/predict/delivery")
def predict_delivery(inp: DeliveryInput):
    model = _load("reg", "delivery_model.joblib")
    X = pd.DataFrame([inp.model_dump()])
    days = float(model.predict(X)[0])
    return {"predicted_delivery_days": round(days, 1)}


class ReviewInput(DeliveryInput):
    delivery_days: float = 12.0
    delivery_delay_days: float = -3.0
    is_late: int = 0


@app.post("/predict/review")
def predict_review(inp: ReviewInput):
    model = _load("clf", "review_model.joblib")
    X = pd.DataFrame([inp.model_dump()])
    proba = float(model.predict_proba(X)[0, 1])
    return {"prob_bad_review": round(proba, 3),
            "prediction": "mala" if proba >= 0.5 else "buena",
            "model": _load("m_clf", "metrics_classification.json")["best_model"]}
