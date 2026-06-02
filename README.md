# Pipeline Full Stack de Minería de Datos — Olist E-Commerce

**Alumno:** Rodrigo Emilio Campuzano Culebro · **Matrícula:** 233283
**Curso:** Minería de Datos · UPCh 2026A · Proyecto Corte 1

Pipeline completo **de datos crudos a un producto usable**: warehouse dimensional
en DuckDB con OLAP, dos modelos de ML (regresión + clasificación) y una aplicación
web (React) que consume todo a través de una API (FastAPI).

## Dataset y preguntas
[Brazilian E-Commerce (Olist)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce):
~100k pedidos reales con productos, clientes, vendedores, pagos, reseñas y geografía.
Datos reales e imperfectos (nulos, categorías faltantes, fechas).

- **Regresión:** ¿cuántos **días tardará la entrega** de un pedido? (`delivery_days`)
- **Clasificación:** ¿el pedido recibirá una **reseña mala** (score ≤ 2)? (desbalanceado)

## Arquitectura (4 capas)
```
data/raw/*.csv ──ETL──> warehouse.duckdb ──┬──> API /olap/*  ──> Dashboard OLAP
  (Olist)        (estrella: fact +         │
                  dim_date/product/         └──> modelos .joblib ──> API /predict/* ──> Formularios
                  customer/seller)                (regresión + clasificación)
```
- **Backend/datos:** Python · DuckDB · scikit-learn · FastAPI
- **Frontend:** React + Vite + Recharts

## Reproducción (pasos exactos)

### 0. Requisitos
- Python 3.12, Node 18+, y una cuenta de Kaggle (para descargar el dataset).

### 1. Dependencias de Python
```bash
python -m venv .venv && source .venv/bin/activate   # opcional
make install            # = pip install -r requirements.txt
```

### 2. Token de Kaggle (una sola vez)
Kaggle exige autenticación para descargar datasets:
1. https://www.kaggle.com → **Settings → API → Create New Token** (descarga `kaggle.json`).
2. Colócalo en `~/.kaggle/kaggle.json` (en Windows: `C:\Users\<tu_usuario>\.kaggle\kaggle.json`).
3. `chmod 600 ~/.kaggle/kaggle.json` (Linux/Mac).

### 3. Pipeline de datos
```bash
make data         # descarga los 9 CSV de Olist a data/raw/
make warehouse    # construye warehouse.duckdb (esquema estrella)
make train        # entrena ambos modelos -> pipeline/artifacts/*.joblib + *.json
```

### 4. Levantar la aplicación (dos terminales)
```bash
make api          # API en http://localhost:8000  (docs: /docs)
make front        # frontend en http://localhost:5173
```
Abre http://localhost:5173.

> Atajo: `make all` corre data + warehouse + train de una vez.

## Estructura del repositorio
```
pipeline/
  00_download_data.py     descarga reproducible de Olist
  schema.sql              DDL del esquema estrella
  01_build_warehouse.py   ETL CSV -> DuckDB
  eda.ipynb               EDA reproducible (sustenta las decisiones)
  dataset.py              marcos de modelado desde el warehouse (define qué ve cada tarea)
  preprocessing.py        ColumnTransformer parametrizado y reutilizable
  02_train_regression.py  entrena/serializa regresión (días de entrega)
  03_train_classification.py  entrena/serializa clasificación (reseña mala)
  artifacts/              modelos .joblib + métricas .json
api/
  db.py                   conexión DuckDB + whitelists OLAP
  main.py                 FastAPI: /olap/*, /predict/*, /meta/*
frontend/                 React + Vite (Dashboard OLAP + 2 formularios)
warehouse.duckdb          se genera en el paso 3
```

## Rigor metodológico
- **Reproducible:** todo se reconstruye con los comandos de arriba; seeds fijos (42).
- **Sin fuga de datos:** `train_test_split` antes de ajustar el preprocesamiento (vive
  dentro del `Pipeline`, se ajusta solo con train); en regresión se excluyen variables
  conocidas solo después de la compra.
- **Métricas justificadas:** RMSE/MAE/R² (regresión); F1/recall/ROC-AUC en vez de
  accuracy por el desbalance de reseñas malas.
- **Limitaciones:** ver el reporte PDF.

## Uso de IA
Ver [AI_USAGE.md](AI_USAGE.md).
