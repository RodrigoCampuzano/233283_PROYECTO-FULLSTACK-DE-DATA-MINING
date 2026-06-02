"""
Descarga reproducible del dataset Olist Brazilian E-Commerce desde Kaggle.

Requisitos (una sola vez):
  1. Crear cuenta en https://www.kaggle.com
  2. Settings -> API -> "Create New Token" -> descarga kaggle.json
  3. Colocarlo en ~/.kaggle/kaggle.json  (o exportar KAGGLE_USERNAME / KAGGLE_KEY)

Uso:
  python pipeline/00_download_data.py

Copia los 9 CSV de Olist a data/raw/.
"""
import os
import shutil
from pathlib import Path

DATASET = "olistbr/brazilian-ecommerce"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

EXPECTED = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Si ya estan los archivos, no volver a descargar
    if all((RAW_DIR / f).exists() for f in EXPECTED):
        print(f"✓ Los {len(EXPECTED)} CSV ya estan en {RAW_DIR}/ — nada que hacer.")
        return

    try:
        import kagglehub
    except ImportError:
        raise SystemExit(
            "Falta kagglehub. Instala dependencias:  pip install -r requirements.txt"
        )

    print(f"Descargando '{DATASET}' desde Kaggle…")
    src = Path(kagglehub.dataset_download(DATASET))

    copied = 0
    for csv in EXPECTED:
        found = next(src.rglob(csv), None)
        if found is None:
            print(f"  ! No se encontro {csv} en la descarga")
            continue
        shutil.copy2(found, RAW_DIR / csv)
        copied += 1
        print(f"  + {csv}")

    print(f"\n✓ {copied}/{len(EXPECTED)} archivos copiados a {RAW_DIR}/")
    if copied != len(EXPECTED):
        raise SystemExit("Descarga incompleta. Revisa tu token de Kaggle.")


if __name__ == "__main__":
    main()
