"""Conexion de solo-lectura al warehouse DuckDB + whitelists OLAP."""
from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "warehouse.duckdb"

# Whitelist de dimensiones (evita inyeccion SQL: el cliente solo manda la clave)
DIMENSIONS = {
    "category": "p.category",
    "customer_state": "c.state",
    "customer_region": "c.region",
    "seller_state": "s.state",
    "seller_region": "s.region",
    "year": "d.year",
    "quarter": "d.quarter",
    "month": "d.month",
}

# Whitelist de medidas
MEASURES = {
    "revenue": "SUM(f.price)",
    "freight": "SUM(f.freight_value)",
    "orders": "COUNT(DISTINCT f.order_id)",
    "items": "COUNT(*)",
    "avg_delivery_days": "AVG(f.delivery_days)",
    "late_rate": "AVG(f.is_late)",
    "avg_review": "AVG(f.review_score)",
}

BASE_FROM = """
FROM fact_order_items f
LEFT JOIN dim_product  p ON f.product_key  = p.product_key
LEFT JOIN dim_customer c ON f.customer_key = c.customer_key
LEFT JOIN dim_seller   s ON f.seller_key   = s.seller_key
LEFT JOIN dim_date     d ON f.date_key     = d.date_key
"""


def connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No existe {DB_PATH}. Construye el warehouse: python pipeline/01_build_warehouse.py"
        )
    return duckdb.connect(str(DB_PATH), read_only=True)


def build_where(filters: dict):
    """filters: {dimension_key: value}. Devuelve (clausula, params) parametrizada."""
    clauses, params = [], []
    for key, val in (filters or {}).items():
        if key not in DIMENSIONS or val in (None, "", "all"):
            continue
        clauses.append(f"{DIMENSIONS[key]} = ?")
        params.append(val)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params
