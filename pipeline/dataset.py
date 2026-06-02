"""
Construye los marcos de datos para modelado A PARTIR DEL WAREHOUSE (DuckDB).
Asi el warehouse es la unica fuente de verdad: EDA, modelos y API leen lo mismo.

Define explicitamente que features ve cada tarea para EVITAR FUGA DE DATOS:

  - Regresion (delivery_days): solo features conocidas en el momento de la COMPRA.
    Se excluyen delivery_delay_days, is_late y review_score (ocurren despues).
  - Clasificacion (review malo): la reseña ocurre DESPUES de la entrega, asi que
    los hechos de entrega (delivery_days, is_late, delay) si son predictores validos.
"""
from pathlib import Path
import duckdb
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "warehouse.duckdb"

# Vista analitica: hecho + dimensiones, con derivadas de fecha
QUERY = """
SELECT
    f.price,
    f.freight_value,
    f.payment_installments,
    f.same_state,
    f.delivery_days,
    f.estimated_days,
    f.delivery_delay_days,
    f.is_late,
    f.review_score,
    f.order_status,
    p.category,
    p.weight_g,
    p.volume_cm3,
    p.photos_qty,
    c.state  AS customer_state,
    c.region AS customer_region,
    s.state  AS seller_state,
    s.region AS seller_region,
    d.month  AS purchase_month,
    d.day_of_week AS purchase_dow
FROM fact_order_items f
LEFT JOIN dim_product  p ON f.product_key  = p.product_key
LEFT JOIN dim_customer c ON f.customer_key = c.customer_key
LEFT JOIN dim_seller   s ON f.seller_key   = s.seller_key
LEFT JOIN dim_date     d ON f.date_key     = d.date_key
"""

# Features compartidas conocidas al momento de la compra
BASE_FEATURES_NUM = ["price", "freight_value", "payment_installments",
                     "weight_g", "volume_cm3", "photos_qty", "estimated_days"]
BASE_FEATURES_CAT = ["category", "customer_state", "customer_region",
                     "seller_state", "seller_region", "purchase_month",
                     "purchase_dow", "same_state"]


def load_frame(db_path: Path = DB_PATH) -> pd.DataFrame:
    if not Path(db_path).exists():
        raise SystemExit(
            f"No existe {db_path}. Ejecuta primero:  python pipeline/01_build_warehouse.py"
        )
    con = duckdb.connect(str(db_path), read_only=True)
    df = con.execute(QUERY).df()
    con.close()
    return df


def regression_xy(df: pd.DataFrame):
    """Target: delivery_days. Solo pedidos entregados con tiempo valido."""
    d = df[(df["order_status"] == "delivered") &
           (df["delivery_days"].notna()) &
           (df["delivery_days"] > 0)].copy()
    num = BASE_FEATURES_NUM
    cat = BASE_FEATURES_CAT
    X = d[num + cat]
    y = d["delivery_days"]
    return X, y, num, cat


def classification_xy(df: pd.DataFrame, bad_threshold: int = 2):
    """Target binario: review malo (score <= bad_threshold) = 1, bueno = 0.
    La reseña es posterior a la entrega -> los hechos de entrega son validos."""
    d = df[(df["order_status"] == "delivered") &
           (df["review_score"].notna())].copy()
    y = (d["review_score"] <= bad_threshold).astype(int)
    num = BASE_FEATURES_NUM + ["delivery_days", "delivery_delay_days"]
    cat = BASE_FEATURES_CAT + ["is_late"]
    X = d[num + cat]
    return X, y, num, cat
