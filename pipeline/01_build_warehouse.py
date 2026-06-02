"""
ETL: de los CSV crudos de Olist al esquema estrella en DuckDB.

  data/raw/*.csv  ->  warehouse.duckdb  (fact_order_items + 4 dimensiones)

Decisiones de modelado dimensional (justificadas en el reporte):
  - Grano del hecho: una linea de pedido (order_item). Es el nivel mas fino
    con medida monetaria (price, freight) y permite agregar hacia arriba.
  - Fecha de referencia: order_purchase_timestamp (cuando ocurre la venta).
  - review_score se trae a nivel pedido (un pedido puede tener >1 review;
    nos quedamos con el primero por fecha de creacion).
  - delivery_days solo existe para pedidos entregados; queda NULL en el resto.

Uso:  python pipeline/01_build_warehouse.py
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
DB_PATH = BASE / "warehouse.duckdb"
SCHEMA = Path(__file__).resolve().parent / "schema.sql"

# Mapeo estado (UF) -> macro-region de Brasil
REGION = {
    "AC": "Norte", "AP": "Norte", "AM": "Norte", "PA": "Norte",
    "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste",
    "PB": "Nordeste", "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste",
    "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MT": "Centro-Oeste",
    "MS": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}


def load_raw():
    f = lambda n: pd.read_csv(RAW / n)
    return {
        "orders": f("olist_orders_dataset.csv"),
        "items": f("olist_order_items_dataset.csv"),
        "products": f("olist_products_dataset.csv"),
        "customers": f("olist_customers_dataset.csv"),
        "sellers": f("olist_sellers_dataset.csv"),
        "reviews": f("olist_order_reviews_dataset.csv"),
        "payments": f("olist_order_payments_dataset.csv"),
        "cat": f("product_category_name_translation.csv"),
    }


def build_fact_base(d):
    orders = d["orders"].copy()
    for c in ["order_purchase_timestamp", "order_delivered_customer_date",
              "order_estimated_delivery_date"]:
        orders[c] = pd.to_datetime(orders[c], errors="coerce")

    # Medidas logisticas (en dias)
    day = np.timedelta64(1, "D")
    orders["delivery_days"] = (
        (orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]) / day
    )
    orders["estimated_days"] = (
        (orders["order_estimated_delivery_date"] - orders["order_purchase_timestamp"]) / day
    )
    orders["delivery_delay_days"] = (
        (orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]) / day
    )
    orders["is_late"] = (orders["delivery_delay_days"] > 0).astype("Int64")
    orders.loc[orders["order_delivered_customer_date"].isna(), "is_late"] = pd.NA

    # review_score a nivel pedido: primer review por fecha de creacion
    rev = d["reviews"].copy()
    rev["review_creation_date"] = pd.to_datetime(rev["review_creation_date"], errors="coerce")
    rev = (rev.sort_values("review_creation_date")
              .drop_duplicates("order_id", keep="first")[["order_id", "review_score"]])

    # installments a nivel pedido (maximo)
    pay = (d["payments"].groupby("order_id")["payment_installments"]
           .max().reset_index())

    # producto con categoria en ingles + volumen
    prod = d["products"].merge(d["cat"], on="product_category_name", how="left")
    prod["category"] = prod["product_category_name_english"].fillna("unknown")
    prod["volume_cm3"] = (prod["product_length_cm"] * prod["product_height_cm"]
                          * prod["product_width_cm"])
    prod = prod.rename(columns={"product_weight_g": "weight_g",
                                "product_photos_qty": "photos_qty"})
    prod = prod[["product_id", "category", "weight_g", "volume_cm3", "photos_qty"]]

    cust = d["customers"][["customer_id", "customer_city", "customer_state"]].copy()
    cust["region"] = cust["customer_state"].map(REGION).fillna("unknown")
    sell = d["sellers"][["seller_id", "seller_city", "seller_state"]].copy()
    sell["region"] = sell["seller_state"].map(REGION).fillna("unknown")

    # Tabla de hechos base: items + todo lo anterior
    fact = (d["items"]
            .merge(orders, on="order_id", how="left")
            .merge(rev, on="order_id", how="left")
            .merge(pay, on="order_id", how="left")
            .merge(prod, on="product_id", how="left")
            .merge(cust, on="customer_id", how="left")
            .merge(sell, on="seller_id", how="left"))

    fact["same_state"] = (fact["customer_state"] == fact["seller_state"]).astype("Int64")
    return fact, prod, cust, sell


def build_dims_and_load(fact, prod, cust, sell):
    # ----- dim_date -----
    dmin = fact["order_purchase_timestamp"].min().normalize()
    dmax = fact["order_purchase_timestamp"].max().normalize()
    dates = pd.date_range(dmin, dmax, freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "date": dates,
        "day": dates.day, "month": dates.month,
        "month_name": dates.strftime("%B"),
        "quarter": dates.quarter, "year": dates.year,
        "day_of_week": dates.strftime("%A"),
    })

    # ----- dim_product (una fila por product_id) -----
    dim_product = prod.drop_duplicates("product_id").reset_index(drop=True)
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    # ----- dim_customer -----
    dim_customer = (cust.drop_duplicates("customer_id").reset_index(drop=True)
                    .rename(columns={"customer_city": "city", "customer_state": "state"}))
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))

    # ----- dim_seller -----
    dim_seller = (sell.drop_duplicates("seller_id").reset_index(drop=True)
                  .rename(columns={"seller_city": "city", "seller_state": "state"}))
    dim_seller.insert(0, "seller_key", range(1, len(dim_seller) + 1))

    # ----- mapear surrogate keys en el hecho -----
    f = fact.copy()
    f["date_key"] = f["order_purchase_timestamp"].dt.strftime("%Y%m%d")
    f["date_key"] = pd.to_numeric(f["date_key"], errors="coerce").astype("Int64")
    f = f.merge(dim_product[["product_id", "product_key"]], on="product_id", how="left")
    f = f.merge(dim_customer[["customer_id", "customer_key"]], on="customer_id", how="left")
    f = f.merge(dim_seller[["seller_id", "seller_key"]], on="seller_id", how="left")
    f = f.reset_index(drop=True)
    f.insert(0, "order_item_sk", range(1, len(f) + 1))

    fact_cols = [
        "order_item_sk", "order_id", "order_item_id", "date_key", "product_key",
        "customer_key", "seller_key", "price", "freight_value", "delivery_days",
        "estimated_days", "delivery_delay_days", "is_late", "review_score",
        "same_state", "payment_installments", "order_status",
    ]
    fact_out = f[fact_cols]

    # ----- cargar a DuckDB -----
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    con.execute(SCHEMA.read_text())

    con.register("v_date", dim_date)
    con.register("v_product", dim_product)
    con.register("v_customer", dim_customer[["customer_key", "customer_id", "city", "state", "region"]])
    con.register("v_seller", dim_seller[["seller_key", "seller_id", "city", "state", "region"]])
    con.register("v_fact", fact_out)

    con.execute("INSERT INTO dim_date SELECT * FROM v_date")
    con.execute("INSERT INTO dim_product SELECT * FROM v_product")
    con.execute("INSERT INTO dim_customer SELECT * FROM v_customer")
    con.execute("INSERT INTO dim_seller SELECT * FROM v_seller")
    con.execute("INSERT INTO fact_order_items SELECT * FROM v_fact")

    print("✓ Warehouse construido en", DB_PATH)
    for t in ["dim_date", "dim_product", "dim_customer", "dim_seller", "fact_order_items"]:
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:20s} -> {n:>7,} filas")
    con.close()


def main():
    missing = [f for f in ["olist_orders_dataset.csv", "olist_order_items_dataset.csv"]
               if not (RAW / f).exists()]
    if missing:
        raise SystemExit(
            f"Faltan CSV en {RAW}/. Ejecuta primero:  python pipeline/00_download_data.py"
        )
    print("Cargando CSV crudos…")
    d = load_raw()
    print("Construyendo tabla de hechos y dimensiones…")
    fact, prod, cust, sell = build_fact_base(d)
    build_dims_and_load(fact, prod, cust, sell)


if __name__ == "__main__":
    main()
